import { useState } from 'react'

const SAMPLE = { event_type: 'Webinar', program: 'Online MBA', title: 'Meet the Online MBA', starts_at: '2027-01-14T18:00',
  audience: 'Working professionals aged 25 to 40', goal: 100, budget: 4000 }
const FIELDS = [['program', 'Program'], ['title', 'Event title'], ['starts_at', 'Date and time', 'datetime-local'],
  ['audience', 'Audience'], ['goal', 'Registration goal', 'number'], ['budget', 'Paid budget (USD)', 'number']]

export default function Brief({ onSubmit, busy }) {
  const [values, setValues] = useState({})
  return (
    <form key={values.title} className="panel grid max-w-3xl gap-5 sm:grid-cols-2"
      onSubmit={e => { e.preventDefault(); onSubmit(Object.fromEntries(new FormData(e.target))) }}>
      <label className="font-medium">Event type
        <select name="event_type" className="mt-1.5" defaultValue={values.event_type}>
          {['Webinar', 'Open house', 'Information session', 'Campus tour'].map(t => <option key={t}>{t}</option>)}
        </select>
      </label>
      {FIELDS.map(([name, label, type = 'text']) => (
        <label key={name} className="font-medium">{label}
          <input className="mt-1.5 font-normal" name={name} type={type} defaultValue={values[name]} required
            min={name === 'goal' ? 1 : name === 'budget' ? 0 : undefined} />
        </label>
      ))}
      <div className="flex flex-wrap gap-3 sm:col-span-2">
        <button className="btn" disabled={busy}>Get recommendations</button>
        <button type="button" className="alt" onClick={() => setValues(SAMPLE)}>Fill sample brief</button>
      </div>
    </form>
  )
}
