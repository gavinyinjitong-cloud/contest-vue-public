const SESSION_KEY = 'contest-vue:session:v1'

export function readSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function getToken() {
  return readSession()?.token || ''
}

export async function apiFetch(path, options = {}) {
  const { skipAuth = false, ...rest } = options
  const headers = new Headers(rest.headers || {})
  if (!headers.has('Content-Type') && rest.body) headers.set('Content-Type', 'application/json')
  const token = getToken()
  if (!skipAuth && token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`/api${path}`, { ...rest, headers })
  const text = await response.text()
  let data = null
  try { data = text ? JSON.parse(text) : null } catch { data = { detail: text } }
  if (!response.ok) {
    throw new Error(data?.detail || `请求失败（${response.status}）`)
  }
  return data
}

export function post(path, body = {}) {
  return apiFetch(path, { method: 'POST', body: JSON.stringify(body) })
}
