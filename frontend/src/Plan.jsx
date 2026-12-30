import { useState } from 'react'
import Stats from './Stats'

export default function Plan({ campaign, onApprove, busy }) {
  const locked = campaign.status !== 'draft'
  const [options, setOptions] = useState(campaign.options)
  const update = (i, patch) => setOptions(options.map((o, j) => j === i ? { ...o, ...patch } : o))
  const chosen = options.filter(o => o.selected)
  const spend = chosen.reduce((sum, o) => sum + Number(o.budget), 0)
  const estimate = chosen.reduce((sum, o) => sum + Math.floor(o.budget / o.cpr), 0)
  const { goal, budget } = campaign.brief
  const over = spend > budget + 0.01
  const percent = Math.round(estimate / goal * 100)

  return (
    <section className="space-y-6">
      <Stats items={[
        ['Channels', chosen.length, `of ${options.length}`],
        ['Est. registrations', estimate, `/ ${goal}`, percent],
        ['Budget used', `$${spend.toLocaleString()}`, over ? 'over limit' : '', spend / budget * 100 || 0],
        ['Goal reached', percent, '%'],
      ]} />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {options.map((o, i) => (
          <div key={o.channel} className={`panel flex flex-col gap-3 ${o.selected ? '!border-brand' : ''}`}>
            <label className="flex items-center gap-3">
              <span className="num">{String(i + 1).padStart(2, '0')}</span>
              <h3 className="flex-1 text-lg">{o.name}</h3>
              <input type="checkbox" checked={o.selected} disabled={locked} onChange={e => update(i, { selected: e.target.checked })} />
            </label>
            <p className="font-medium">{o.audience}</p>
            <p className="flex-1 text-sm text-muted">{o.reason}.</p>
            <div className="flex items-end justify-between gap-3 border-t border-line pt-3">
              <label className="eyebrow w-32">Budget ($)
                <input className="mt-1 text-base" type="number" min="0" value={o.budget} disabled={locked} onChange={e => update(i, { budget: e.target.value })} />
              </label>
              <p className="text-right text-sm text-muted"><b className="block text-3xl text-ink">{Math.floor(o.budget / o.cpr)}</b>est. at ${o.cpr} each</p>
            </div>
          </div>
        ))}
      </div>
      {!locked && <button className="btn" disabled={busy || !chosen.length || over}
        onClick={() => onApprove(chosen.map(o => ({ channel: o.channel, budget: Number(o.budget) })))}>✦ Approve plan and write drafts</button>}
    </section>
  )
}
