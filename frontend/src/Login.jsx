import { useState } from 'react'

export default function Login({ onLogin }) {
  const [error, setError] = useState('')
  async function signIn(email, password) {
    setError('')
    try {
      const response = await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) })
      if (!response.ok) return setError(response.status === 401 ? 'Wrong email or password' : 'Sign-in failed')
      onLogin(await response.json())
    } catch { setError('Cannot reach the server') }
  }
  return (
    <main className="mx-auto grid min-h-screen max-w-5xl items-center gap-10 p-6 md:grid-cols-2">
      <div>
        <p className="eyebrow"><span className="mr-2 text-brand">●</span>Connected University</p>
        <h1 className="mt-3 text-6xl leading-none">Campaigns, <em className="font-serif font-normal text-brand">approved</em></h1>
        <p className="mt-5 text-muted">Turn an event brief into checked, ready-to-launch campaigns.</p>
      </div>
      <form className="panel space-y-4" onSubmit={e => { e.preventDefault(); signIn(e.target.email.value, e.target.password.value) }}>
        <h2 className="text-2xl">Sign in</h2>
        <label className="block">Email<input name="email" type="email" required /></label>
        <label className="block">Password<input name="password" type="password" required /></label>
        {error && <p role="alert" className="text-red-500">{error}</p>}
        <button className="btn w-full">Sign in</button>
        <p className="eyebrow pt-2">Demo accounts</p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="alt" onClick={() => signIn('maya@example.edu', 'demo1234')}>Maya, Marketing</button>
          <button type="button" className="alt" onClick={() => signIn('adam@example.edu', 'demo1234')}>Adam, Advisor</button>
        </div>
      </form>
    </main>
  )
}
