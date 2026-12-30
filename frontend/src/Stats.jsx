export default function Stats({ items }) {
  return (
    <dl className="grid grid-cols-2 border-y border-line md:grid-cols-4">
      {items.map(([label, value, suffix, percent]) => (
        <div key={label} className="border-line p-4 not-first:border-l">
          <dt className="eyebrow">{label}</dt>
          <dd className="mt-2 text-4xl font-bold">{value}<span className="ml-1 font-serif text-lg font-normal italic text-muted">{suffix}</span></dd>
          {percent != null && <div className="mt-3 h-1 rounded bg-line"><div className="h-1 rounded bg-brand transition-all" style={{ width: `${Math.min(percent, 100)}%` }} /></div>}
        </div>
      ))}
    </dl>
  )
}
