export async function call(token, path, method = 'GET', body) {
  const response = await fetch('/api' + path, {
    method,
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = [data.detail || 'Request failed. Is the API running?'].flat()
    const error = new Error(detail.map(d => d.msg ? `${d.loc.at(-1)}: ${d.msg}` : d).join('. '))
    error.status = response.status
    throw error
  }
  return data
}
