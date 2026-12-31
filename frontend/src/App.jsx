import { useCallback, useEffect, useState } from 'react'
import { call } from './api'
import Asset from './Asset'
import Brief from './Brief'
import Chat from './Chat'
import Login from './Login'
import Plan from './Plan'
import Stats from './Stats'


const COLUMNS = [['Needs review', a => a.status !== 'approved' && !a.issues.length], ['Blocked', a => a.issues.length], ['Approved', a => a.status === 'approved']]

export default function App() {
  const [session, setSession] = useState(() => JSON.parse(localStorage.getItem('session') || 'null'))
  const token = session?.token
  const [list, setList] = useState([])
  const [id, setId] = useState(null)
  const [state, setState] = useState({ loading: true })
  const [log, setLog] = useState(null)
  const [modal, setModal] = useState(null)
  const [focus, setFocus] = useState('All')
  const [query, setQuery] = useState('')
  const [command, setCommand] = useState('')
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'dark')

  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem('theme', theme) }, [theme])
  useEffect(() => {
    const onKey = e => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') { e.preventDefault(); setCommand(''); setModal('command') }
      if (e.key === '/' && !/INPUT|TEXTAREA/.test(e.target.tagName)) { e.preventDefault(); document.getElementById('search')?.focus() }
      if (e.key === 'Escape') { setModal(null); setLog(null) }
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [])

  const signOut = useCallback(() => { localStorage.removeItem('session'); setModal(null); setSession(null) }, [])
  const load = useCallback(async () => {
    if (!token) return
    setState({ loading: true }); setList([]); setId(null); setLog(null)
    try {
      const data = await call(token, '/campaigns')
      setList(data); setId(data[0]?.id ?? null); setState({})
    } catch (e) {
      if (e.status === 401) signOut()
      else setState({ error: e.message, denied: e.status === 403 })
    }
  }, [token, signOut])
  useEffect(() => { load() }, [load])

  async function act(path, method, body) {
    setState({ busy: true })
    try {
      const data = await call(token, path, method, body)
      if (data.deleted) {
        const rest = list.filter(c => c.id !== data.deleted)
        setList(rest); setId(rest[0]?.id ?? null)
      } else {
        setList(l => l.some(c => c.id === data.id) ? l.map(c => c.id === data.id ? data : c) : [data, ...l])
        setId(data.id)
      }
      setState({})
      return true
    } catch (e) { if (e.status === 401) signOut(); setState({ error: e.message }); return false }
  }

  const campaign = list.find(c => c.id === id)
  const assets = campaign?.assets || []
  const approved = assets.filter(a => a.status === 'approved').length
  const launched = campaign?.status === 'launched'
  const chosen = campaign?.options.filter(o => o.selected) || []
  const names = Object.fromEntries(campaign?.options.map(o => [o.channel, o.name]) || [])
  const titleOf = a => a.kind === 'ad' ? `${names[a.channel]} ad` : a.kind === 'landing' ? 'Landing page' : 'Registration form'
  const visible = assets.filter(a => (focus === 'All' || (focus === 'Ads') === (a.kind === 'ad'))
    && (titleOf(a) + JSON.stringify(a.content)).toLowerCase().includes(query.toLowerCase()))
  const openLog = () => call(token, '/audit').then(setLog).catch(e => setState({ error: e.message }))
  const words = (state.denied ? 'No access' : campaign?.brief.title || 'New campaign').split(' ')
  const cut = words.length - (words.length > 3 ? 2 : 1)
  const stage = !campaign ? 'Brief' : campaign.status === 'draft' ? 'Plan' : launched ? 'Live' : 'Review'
  const plan = campaign && <Plan key={`${campaign.id}-${campaign.status}`} campaign={campaign} busy={state.busy}
    onApprove={options => act(`/campaigns/${campaign.id}/plan`, 'POST', { options })} />
  const commands = [['New campaign', () => setId(null)], ['Open activity log', openLog],
    ['Toggle light or dark', () => setTheme(theme === 'dark' ? 'light' : 'dark')],
    ['Log out', signOut]]
    .filter(([label]) => label.toLowerCase().includes(command.toLowerCase()))
  const run = fn => { setModal(null); fn() }

  if (!session) return <Login onLogin={s => { localStorage.setItem('session', JSON.stringify(s)); setState({ loading: true }); setSession(s) }} />

  return (
    <div className="mx-auto max-w-6xl px-4 pb-24">
      <nav className="panel sticky top-4 z-20 flex flex-wrap items-center gap-3 !rounded-[2rem] !p-2.5">
        <b className="px-2 text-lg"><span className="text-brand">/</span>Connected <span className="text-brand">•</span></b>
        <select aria-label="Campaign" className="!w-52 !rounded-full" value={id ?? ''} disabled={state.denied} onChange={e => setId(Number(e.target.value) || null)}>
          <option value="">+ New campaign</option>
          {list.map(c => <option key={c.id} value={c.id}>#{c.id} {c.brief.title}</option>)}
        </select>
        <input id="search" className="min-w-40 flex-1 !rounded-full md:max-w-56" placeholder="Search drafts   /" value={query} onChange={e => setQuery(e.target.value)} />
        <button className="alt ml-auto" onClick={() => { setCommand(''); setModal('command') }}>Command <kbd className="text-muted">Ctrl K</kbd></button>
        <span className="text-sm text-muted">{session.email.split('@')[0]} · {session.role}</span>
        <button className="alt" onClick={signOut}>Log out</button>
        <button className="alt" aria-label="Toggle theme" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>◐</button>
      </nav>

      <header className="pb-8 pt-16">
        <p className="eyebrow"><span className="mr-2 text-brand">●</span>{state.denied ? 'Restricted' : stage}</p>
        <h1 className="mt-3 text-5xl leading-none md:text-7xl">{words.slice(0, cut).join(' ')} <em className="font-serif font-normal text-brand">{words.slice(cut).join(' ')}</em></h1>
        {campaign && <div className="mt-6 flex flex-wrap items-center gap-3">
          <span className="alt">{campaign.brief.program}, {new Date(campaign.brief.starts_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}</span>
          <button className="alt" onClick={openLog}>✦ Activity log</button>
          {campaign.status === 'planned' && <button className="alt" onClick={() => setModal('reset')}>↺ Reset plan</button>}
          {!launched && <button className="alt text-red-500" onClick={() => setModal('delete')}>Delete campaign</button>}
        </div>}
      </header>

      <main className="space-y-6">
        {state.error && <p role="alert" className="rounded-2xl bg-red-500/15 p-4 text-red-500">{state.error}</p>}
        {state.loading ? <p className="panel animate-pulse">Loading campaigns…</p>
          : state.denied ? <p className="panel">Switch to a marketing user to use the planner.</p>
          : !campaign ? <Brief busy={state.busy} onSubmit={b => act('/campaigns', 'POST', b)} />
          : campaign.status === 'draft' ? plan : <>
            <div className="flex flex-wrap items-center gap-2"><span className="eyebrow mr-2">Focus</span>
              {['All', 'Ads', 'Pages'].map(f => <button key={f} aria-pressed={focus === f} className={`alt ${focus === f ? 'chip-on' : ''}`} onClick={() => setFocus(f)}>{f}</button>)}
            </div>
            <Stats items={[['Channels', chosen.length, 'live plan'], ['Assets', assets.length, 'drafts'],
              ['Blocked', assets.filter(a => a.issues.length).length, 'to fix'], ['Approved', Math.round(approved / assets.length * 100), '%', approved / assets.length * 100]]} />
            {launched && <div className="panel !border-emerald-500"><h2 className="text-2xl">Launched (simulated)</h2>
              <ul className="mt-2 list-disc pl-5">{chosen.map(o => <li key={o.channel}>{o.name}, ${o.budget.toLocaleString()}</li>)}<li>Landing page and registration form</li></ul></div>}
            <div className="grid items-start gap-4 lg:grid-cols-3">
              {COLUMNS.map(([name, match], i) => {
                const cards = visible.filter(match)
                return <section key={name} className="panel space-y-3 !p-3">
                  <h2 className="flex items-center gap-3 px-2"><span className="num">0{i + 1}</span>{name}<span className="ml-auto rounded-full border border-line px-3 text-sm">{cards.length}</span></h2>
                  {cards.map(a => <Asset key={a.id} asset={a} title={titleOf(a)} locked={launched} busy={state.busy} act={act} />)}
                  {!cards.length && <p className="p-4 text-center text-sm text-muted">Nothing here</p>}
                </section>
              })}
            </div>
            <details className="panel"><summary className="cursor-pointer font-semibold">Approved plan</summary><div className="mt-4">{plan}</div></details>
            {!launched && <button className="btn" disabled={!assets.length || approved < assets.length} onClick={() => setModal('launch')}>Launch campaigns ({approved}/{assets.length} approved)</button>}
          </>}
      </main>

      {!state.denied && !state.loading && <Chat token={token} campaign={campaign} act={act} busy={state.busy} error={state.error} titleOf={titleOf} />}
      {state.busy && <p role="status" className="chip-on fixed bottom-4 right-4 z-40 rounded-full px-4 py-2">Working…</p>}
      {modal && <div className="fixed inset-0 z-30 grid place-items-center bg-black/60 p-4" onClick={e => e.target === e.currentTarget && setModal(null)}>
        <div role="dialog" aria-modal="true" className="panel w-full max-w-sm space-y-3 !bg-solid">
          {modal === 'reset' || modal === 'delete' ? <>
            <h2 className="text-2xl">{modal === 'reset' ? 'Reset this plan?' : 'Delete this campaign?'}</h2>
            <p>{modal === 'reset' ? 'Drafts and approvals are removed. The brief and channel choices stay.' : 'It leaves your list. The activity log is kept.'}</p>
            <div className="flex gap-2"><button className="btn" disabled={state.busy} onClick={async () => {
              await (modal === 'reset' ? act(`/campaigns/${campaign.id}/reset`, 'POST') : act(`/campaigns/${campaign.id}`, 'DELETE'))
              setModal(null)
            }}>Yes, {modal}</button><button className="alt" onClick={() => setModal(null)}>Cancel</button></div>
          </> : modal === 'launch' ? <>
            <h2 className="text-2xl">Launch all campaigns?</h2>
            <p>{chosen.map(o => o.name).join(', ')} will go live in this simulation. Editing locks afterwards.</p>
            <div className="flex gap-2"><button className="btn" disabled={state.busy} onClick={async () => { await act(`/campaigns/${campaign.id}/launch`, 'POST', { confirm: true }); setModal(null) }}>Confirm launch</button>
              <button className="alt" onClick={() => setModal(null)}>Cancel</button></div>
          </> : <>
            <input autoFocus placeholder="Type a command" value={command} onChange={e => setCommand(e.target.value)} onKeyDown={e => e.key === 'Enter' && commands[0] && run(commands[0][1])} />
            {commands.map(([label, fn]) => <button key={label} className="alt block w-full text-left" onClick={() => run(fn)}>{label}</button>)}
          </>}
        </div>
      </div>}
      {log && <aside className="fixed inset-y-0 right-0 z-30 w-full max-w-sm overflow-y-auto border-l border-line bg-solid p-6">
        <div className="flex justify-between"><h2 className="text-2xl">Activity log</h2><button className="alt" onClick={() => setLog(null)}>Close</button></div>
        {!log.length && <p className="mt-4">Nothing logged yet. Create a brief to start.</p>}
        {log.map(a => <div key={a.id} className="border-b border-line py-3"><b className="capitalize">{a.action.replace('_', ' ')}</b><p className="text-sm">{a.detail}</p>
          <p className="text-sm text-muted">{a.user}, {new Date(a.at).toLocaleString()}, campaign {a.campaign_id}</p></div>)}
      </aside>}
    </div>
  )
}
