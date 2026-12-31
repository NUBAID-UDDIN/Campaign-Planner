import { useState } from 'react'
import { call } from './api'
import Preview from './Preview'

const EXAMPLE = 'Plan a webinar for the Online MBA on Jan 14 with $4,000'
const estimate = o => Math.floor(o.budget / o.cpr)

function suggest(campaign, wanted) {
  if (wanted.length) return campaign.options.filter(o => wanted.includes(o.channel))
  const picked = []
  let total = 0
  for (const o of [...campaign.options].sort((a, b) => a.cpr - b.cpr)) {
    if (total >= campaign.brief.goal) break
    picked.push(o)
    total += estimate(o)
  }
  return picked
}

export default function Chat({ token, campaign, act, busy, error, titleOf }) {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [messages, setMessages] = useState([])
  const [pending, setPending] = useState('')
  const [wanted, setWanted] = useState([])
  const say = (who, line) => setMessages(m => [...m, { who, line }])

  async function send(e) {
    e.preventDefault()
    const line = text.trim()
    if (!line) return
    setText('')
    say('you', line)
    if (/^(yes|ok|confirm|approve|launch)\b/i.test(line)) return say('bot', 'Typing never approves or launches. Use the Confirm button.')
    const message = pending ? `${pending}. ${line}` : line
    try {
      const reply = await call(token, '/chat', 'POST', { message })
      if (reply.missing.length) {
        setPending(message)
        return say('bot', `I still need the ${reply.missing.join(', ')}.`)
      }
      setPending('')
      setWanted(reply.channels)
      if (await act('/campaigns', 'POST', reply.brief))
        say('bot', `I created the brief.${reply.assumed.length ? ` I assumed ${reply.assumed.join('; ')}.` : ''}`)
    } catch (err) { say('bot', err.message) }
  }

  const next = campaign?.assets.find(a => a.status !== 'approved')
  let step = null
  if (campaign?.status === 'draft') {
    const picked = suggest(campaign, wanted)
    step = <>
      <p className="font-semibold">Suggested plan for {campaign.brief.title}</p>
      <ul className="text-sm">{picked.map(o => <li key={o.channel}>{o.name}: ${o.budget.toLocaleString()}, {estimate(o)} est.</li>)}</ul>
      <p className="text-sm text-muted">{picked.reduce((sum, o) => sum + estimate(o), 0)} of {campaign.brief.goal} registrations. To change budgets, use the main screen.</p>
      <button className="btn" disabled={busy || !picked.length} onClick={() => act(`/campaigns/${campaign.id}/plan`, 'POST', { options: picked.map(o => ({ channel: o.channel, budget: o.budget })) })}>Confirm: approve plan</button>
    </>
  } else if (campaign?.status === 'planned' && next) {
    step = <>
      <p className="font-semibold">Review: {titleOf(next)}</p>
      <div className="paper"><Preview {...next} /></div>
      {next.issues.map(issue => <p key={issue} className="text-sm text-red-500">{issue}</p>)}
      {next.issues.length
        ? <button className="btn" disabled={busy} onClick={() => act(`/assets/${next.id}/fix`, 'POST')}>Fix for me</button>
        : <button className="btn" disabled={busy} onClick={() => act(`/assets/${next.id}/approve`, 'POST')}>Confirm: approve</button>}
    </>
  } else if (campaign?.status === 'planned') {
    step = <>
      <p className="font-semibold">Every draft of {campaign.brief.title} is approved.</p>
      <button className="btn" disabled={busy} onClick={() => act(`/campaigns/${campaign.id}/launch`, 'POST', { confirm: true })}>Confirm: launch</button>
    </>
  } else if (campaign?.status === 'launched') {
    step = <p>{campaign.brief.title} is live (simulated): {campaign.options.filter(o => o.selected).map(o => o.name).join(', ')}, landing page and form.</p>
  }

  if (!open) return <button className="btn fixed bottom-4 left-4 z-20 shadow-xl" onClick={() => setOpen(true)}>✦ Chat planner</button>
  return (
    <aside className="fixed inset-y-0 right-0 z-20 flex w-full max-w-sm flex-col gap-3 border-l border-line bg-solid p-5 shadow-2xl">
      <div className="flex items-center justify-between"><h2 className="text-2xl">Chat planner</h2><button className="alt" onClick={() => setOpen(false)}>Close</button></div>
      <div className="flex-1 space-y-3 overflow-y-auto">
        {!messages.length && <button className="alt text-left" onClick={() => setText(EXAMPLE)}>Try: {EXAMPLE}</button>}
        {messages.map((m, i) => <p key={i} className={`w-fit max-w-[85%] rounded-2xl px-3 py-2 ${m.who === 'you' ? 'chip-on ml-auto' : 'border border-line'}`}>{m.line}</p>)}
        {step && <div className="space-y-3 rounded-2xl border border-line p-4">{step}</div>}
        {error && <p role="alert" className="text-sm text-red-500">{error}</p>}
      </div>
      <form className="flex gap-2" onSubmit={send}>
        <input aria-label="Message" placeholder="Describe your event" maxLength={300} value={text} onChange={e => setText(e.target.value)} />
        <button className="btn" disabled={busy}>Send</button>
      </form>
    </aside>
  )
}
