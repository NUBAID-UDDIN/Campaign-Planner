from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .auth import login, marketing_user
from .chat import parse
from .checks import LIMITS, check
from .db import Asset, Audit, Base, Campaign, Session, engine
from .fix import fix
from .generator import get_generator
from .recommend import recommend

def database():
    with Session() as session:
        yield session


class Brief(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event_type: str = Field(min_length=1, max_length=60)
    program: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=120)
    starts_at: datetime
    audience: str = Field(min_length=1, max_length=200)
    goal: int = Field(gt=0)
    budget: float = Field(ge=0, allow_inf_nan=False)


class Choice(BaseModel):
    channel: str
    budget: float = Field(ge=0, allow_inf_nan=False)


class Plan(BaseModel):
    options: list[Choice] = Field(min_length=1)


class FormField(BaseModel):
    name: str
    label: str
    type: str
    required: bool


class Edit(BaseModel):
    content: dict


class Login(BaseModel):
    email: str
    password: str


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)


class Launch(BaseModel):
    confirm: bool = False


def view(c: Campaign) -> dict:
    return {"id": c.id, "brief": c.brief, "options": c.options, "status": c.status,
            "assets": [{"id": a.id, "kind": a.kind, "channel": a.channel, "content": a.content,
                        "status": a.status, "limits": LIMITS.get(a.channel, {}), "issues": check(a.kind, a.channel, a.content)}
                       for a in c.assets]}


def find(db, model, key):
    row = db.get(model, key)
    if not row:
        raise HTTPException(404, "Not found")
    return row


def open_asset(db, asset_id):
    asset = find(db, Asset, asset_id)
    if find(db, Campaign, asset.campaign_id).status != "planned":
        raise HTTPException(409, "This campaign is locked")
    return asset


def save(db, user, action, campaign_id, detail=""):
    """Commits the change and its audit entry together."""
    db.add(Audit(user=user, action=action, campaign_id=campaign_id, detail=detail))
    db.commit()
    return view(db.get(Campaign, campaign_id))


api = APIRouter(prefix="/api", dependencies=[Depends(marketing_user)])


@api.get("/campaigns")
def list_campaigns(db=Depends(database)):
    return [view(c) for c in db.query(Campaign).filter(Campaign.status != "deleted").order_by(Campaign.id.desc())]


@api.post("/campaigns", status_code=201)
def create(brief: Brief, user=Depends(marketing_user), db=Depends(database)):
    data = brief.model_dump(mode="json")
    campaign = Campaign(brief=data, options=recommend(data))
    db.add(campaign)
    db.flush()
    return save(db, user, "create_brief", campaign.id, brief.title)


@api.post("/campaigns/{campaign_id}/plan")
def approve_plan(campaign_id: int, plan: Plan, user=Depends(marketing_user), db=Depends(database)):
    campaign = find(db, Campaign, campaign_id)
    if campaign.status != "draft":
        raise HTTPException(409, "Plan is already approved")
    chosen = {o.channel: o.budget for o in plan.options}
    if len(chosen) != len(plan.options) or not set(chosen) <= {o["channel"] for o in campaign.options}:
        raise HTTPException(422, "Unknown or duplicate channel")
    if sum(chosen.values()) > campaign.brief["budget"] + 0.01:
        raise HTTPException(422, "Selected budgets exceed the paid budget")
    campaign.options = [{**o, "selected": o["channel"] in chosen,
                         "budget": chosen.get(o["channel"], o["budget"])} for o in campaign.options]
    campaign.status = "planned"
    generator = get_generator()
    for kind, channel in [*(("ad", ch) for ch in chosen), ("landing", ""), ("form", "")]:
        db.add(Asset(campaign_id=campaign.id, kind=kind, channel=channel,
                     content=generator.generate(kind, channel, campaign.brief)))
    return save(db, user, "approve_plan", campaign.id, ", ".join(chosen))


@api.put("/assets/{asset_id}")
def edit(asset_id: int, body: Edit, user=Depends(marketing_user), db=Depends(database)):
    asset = open_asset(db, asset_id)
    content = body.content
    if set(content) != set(asset.content):
        raise HTTPException(422, "Content has the wrong fields")
    for key, value in content.items():
        if key == "fields":
            try:
                content[key] = [FormField.model_validate(f).model_dump() for f in value]
            except (ValueError, TypeError):
                raise HTTPException(422, "Invalid form fields")
        elif not isinstance(value, str):
            raise HTTPException(422, f"{key} must be text")
    asset.content, asset.status = content, "draft"  # any edit needs re-approval
    return save(db, user, "edit", asset.campaign_id, f"asset {asset_id}")


@api.post("/assets/{asset_id}/regenerate")
def regenerate(asset_id: int, user=Depends(marketing_user), db=Depends(database)):
    asset = open_asset(db, asset_id)
    brief = db.get(Campaign, asset.campaign_id).brief
    asset.variant += 1
    asset.content = get_generator().generate(asset.kind, asset.channel, brief, asset.variant)
    asset.status = "draft"
    return save(db, user, "regenerate", asset.campaign_id, f"asset {asset_id}")


@api.post("/assets/{asset_id}/approve")
def approve(asset_id: int, user=Depends(marketing_user), db=Depends(database)):
    asset = open_asset(db, asset_id)
    if issues := check(asset.kind, asset.channel, asset.content):
        raise HTTPException(422, issues)
    asset.status = "approved"
    return save(db, user, "approve", asset.campaign_id, f"asset {asset_id}")


@api.post("/campaigns/{campaign_id}/launch")
def launch(campaign_id: int, body: Launch, user=Depends(marketing_user), db=Depends(database)):
    campaign = find(db, Campaign, campaign_id)
    if campaign.status != "planned":
        raise HTTPException(409, "Only an approved, unlaunched plan can launch")
    if any(a.status != "approved" or check(a.kind, a.channel, a.content) for a in campaign.assets):
        raise HTTPException(409, "Every asset must be approved first")
    if not body.confirm:
        raise HTTPException(400, "Launch needs confirmation")
    campaign.status = "launched"
    live = ", ".join(o["name"] for o in campaign.options if o["selected"])
    return save(db, user, "launch", campaign.id, live)


@api.post("/assets/{asset_id}/fix")
def auto_fix(asset_id: int, user=Depends(marketing_user), db=Depends(database)):
    asset = open_asset(db, asset_id)
    brief = db.get(Campaign, asset.campaign_id).brief
    asset.content = fix(asset.kind, asset.channel, asset.content, brief)
    asset.status = "draft"
    return save(db, user, "auto_fix", asset.campaign_id, f"asset {asset_id}")


@api.post("/campaigns/{campaign_id}/reset")
def reset(campaign_id: int, user=Depends(marketing_user), db=Depends(database)):
    campaign = find(db, Campaign, campaign_id)
    if campaign.status != "planned":
        raise HTTPException(409, "Only an unlaunched, approved plan can be reset")
    for asset in campaign.assets:
        db.delete(asset)
    campaign.status = "draft"
    return save(db, user, "reset_plan", campaign.id)


@api.delete("/campaigns/{campaign_id}")
def delete(campaign_id: int, user=Depends(marketing_user), db=Depends(database)):
    campaign = find(db, Campaign, campaign_id)
    if campaign.status not in ("draft", "planned"):
        raise HTTPException(409, "Launched or deleted campaigns cannot be deleted")
    campaign.status = "deleted"  # soft delete: history stays and ids are never reused
    save(db, user, "delete_campaign", campaign.id, campaign.brief["title"])
    return {"deleted": campaign_id}


@api.post("/chat")
def chat(body: Message):
    return parse(body.message, date.today())


@api.get("/audit")
def audit(db=Depends(database)):
    return [{"id": a.id, "at": a.at, "user": a.user, "action": a.action,
             "campaign_id": a.campaign_id, "detail": a.detail}
            for a in db.query(Audit).order_by(Audit.id.desc())]


Base.metadata.create_all(engine)
app = FastAPI(title="Connected University Campaign Planner")
app.include_router(api)


@app.post("/api/login")
def sign_in(body: Login):
    return login(body.email.strip().lower(), body.password)


dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
