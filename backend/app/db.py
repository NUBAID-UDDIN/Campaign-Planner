import os
from datetime import datetime, timezone

from sqlalchemy import DDL, JSON, ForeignKey, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

URL = os.getenv("DATABASE_URL") or "sqlite:///planner.db"
for prefix in ("postgres://", "postgresql://"):
    if URL.startswith(prefix):
        URL = "postgresql+psycopg://" + URL.removeprefix(prefix)
engine = create_engine(URL, pool_pre_ping=True, connect_args=(
    {"check_same_thread": False} if URL.startswith("sqlite") else {"prepare_threshold": None}))
Session = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[int] = mapped_column(primary_key=True)
    brief: Mapped[dict] = mapped_column(JSON)
    options: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="draft")  # draft -> planned -> launched
    assets: Mapped[list["Asset"]] = relationship(order_by="Asset.id")


class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"))
    kind: Mapped[str]  # ad | landing | form
    channel: Mapped[str] = mapped_column(default="")
    content: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="draft")  # draft | approved
    variant: Mapped[int] = mapped_column(default=0)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[str] = mapped_column(default=lambda: datetime.now(timezone.utc).isoformat())
    user: Mapped[str]
    action: Mapped[str]
    campaign_id: Mapped[int]
    detail: Mapped[str] = mapped_column(default="")


# The database itself refuses to rewrite history.
for op in ("UPDATE", "DELETE"):
    trigger = DDL(f"CREATE TRIGGER audit_no_{op.lower()} BEFORE {op} ON audit "
                  "BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END")
    event.listen(Audit.__table__, "after_create", trigger.execute_if(dialect="sqlite"))

for statement in (
    "CREATE OR REPLACE FUNCTION audit_is_append_only() RETURNS trigger LANGUAGE plpgsql "
    "AS $$ BEGIN RAISE EXCEPTION 'audit log is append-only'; END $$",
    "CREATE TRIGGER audit_locked BEFORE UPDATE OR DELETE ON audit "
    "FOR EACH ROW EXECUTE FUNCTION audit_is_append_only()",
):
    event.listen(Audit.__table__, "after_create", DDL(statement).execute_if(dialect="postgresql"))
