export default function Preview({ kind, channel, content: c }) {
  if (kind === 'form') return (
    <div className="space-y-3 rounded-xl bg-slate-50 p-4">
      <p className="font-display text-lg font-bold">{c.title}</p>
      {c.fields.map(f => f.type === 'checkbox'
        ? <label key={f.name} className="flex gap-2 text-sm"><input type="checkbox" disabled />{f.label}</label>
        : <label key={f.name} className="block text-sm">{f.label}<input disabled type={f.type} /></label>)}
    </div>
  )
  if (kind === 'landing') return (
    <div className="overflow-hidden rounded-xl border border-slate-200">
      <p className="bg-slate-100 px-3 py-1.5 text-xs text-muted">connected.example.edu/events</p>
      <div className="bg-night p-6 text-white"><p className="font-display text-2xl font-bold">{c.headline}</p><p className="mt-1 text-indigo-200">{c.subheadline}</p></div>
      <div className="space-y-3 p-5"><p>{c.body}</p><span className="inline-block rounded-lg bg-night px-4 py-2 font-semibold text-white">{c.cta}</span></div>
    </div>
  )
  if (channel === 'google_search') return (
    <div className="rounded-xl border border-slate-200 p-4">
      <p className="text-xs text-muted"><b className="text-ink">Sponsored</b> connected.example.edu</p>
      <p className="text-xl text-[#1a0dab]">{c.headline}</p><p className="text-sm text-slate-600">{c.description}</p>
    </div>
  )
  if (channel === 'email') return (
    <div className="rounded-xl border border-slate-200">
      <p className="border-b border-slate-200 px-4 py-2 text-sm text-muted">From: events@connected.example.edu</p>
      <div className="p-4"><p className="font-semibold">{c.headline}</p><p className="mt-2">{c.description}</p></div>
    </div>
  )
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200">
      <div className="p-4"><p className="font-semibold">Connected University</p>
        <p className="text-xs text-muted">{channel === 'organic' ? 'Post' : 'Sponsored'}</p><p className="mt-2">{c.description}</p></div>
      <p className="bg-night px-4 py-10 text-center font-display text-2xl font-bold text-white">{c.headline}</p>
    </div>
  )
}
