import { useState } from 'react'
import Preview from './Preview'

export default function Asset({ asset, title, locked, busy, act }) {
  const [draft, setDraft] = useState(null)
  const approved = asset.status === 'approved'
  const set = (key, value) => setDraft({ ...draft, [key]: value })
  const [tone, label] = asset.issues.length ? ['bg-red-500/15 text-red-500', 'Blocked']
    : approved ? ['bg-emerald-500/15 text-emerald-500', 'Approved'] : ['bg-amber-500/15 text-amber-500', 'Needs review']

  return (
    <article className="panel space-y-4">
      <header className="flex justify-between gap-2">
        <h3 className="text-lg">{title}</h3>
        <span className={`rounded-full px-3 py-1 text-sm font-semibold ${tone}`}>{label}</span>
      </header>
      {!draft ? <div className="paper"><Preview {...asset} /></div> : Object.entries(draft).map(([key, value]) => key === 'fields' ? (
        <div key={key} className="space-y-2">
          {value.map((f, i) => (
            <div key={f.name} className="flex gap-2">
              <input value={f.label} aria-label={f.name}
                onChange={e => set(key, value.map((x, j) => j === i ? { ...x, label: e.target.value } : x))} />
              <button className="text-sm text-red-700" onClick={() => set(key, value.filter((_, j) => j !== i))}>Remove</button>
            </div>
          ))}
        </div>
      ) : (
        <label key={key} className="block text-sm font-medium capitalize">{key}
          <span className={`float-right font-normal ${value.length > asset.limits[key] ? 'text-red-700' : 'text-muted'}`}>
            {value.length}{asset.limits[key] && ` / ${asset.limits[key]}`}
          </span>
          <textarea className="mt-1 font-normal" rows={key === 'body' || key === 'description' ? 3 : 1} value={value} onChange={e => set(key, e.target.value)} />
        </label>
      ))}
      {asset.issues.map(issue => <p key={issue} role="alert" className="rounded-lg bg-red-500/15 px-3 py-2 text-sm text-red-500">{issue}</p>)}
      {!locked && (
        <div className="flex flex-wrap gap-2">
          {draft ? <>
            <button className="btn" disabled={busy}
              onClick={async () => { if (await act(`/assets/${asset.id}`, 'PUT', { content: draft })) setDraft(null) }}>Save changes</button>
            <button className="alt" onClick={() => setDraft(null)}>Cancel</button>
          </> : <>
            {asset.issues.length > 0
              ? <button className="btn" disabled={busy} onClick={() => act(`/assets/${asset.id}/fix`, 'POST')}>✦ Fix for me</button>
              : <button className="btn" disabled={busy || approved} onClick={() => act(`/assets/${asset.id}/approve`, 'POST')}>Approve</button>}
            <button className="alt" onClick={() => setDraft(asset.content)}>Edit</button>
            <button className="alt" disabled={busy} onClick={() => act(`/assets/${asset.id}/regenerate`, 'POST')}>Regenerate</button>
          </>}
        </div>
      )}
    </article>
  )
}
