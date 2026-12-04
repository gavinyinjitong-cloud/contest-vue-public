import { apiFetch, getToken } from './http'

let socket = null
let retry = 0
let stopped = false

export async function bootstrapServer(store, publicMode = false) {
  if (!publicMode && !getToken()) return
  const snapshot = await apiFetch(publicMode ? '/screen' : '/state')
  store.hydrateSnapshot?.(snapshot)
  connectSocket(store, publicMode)
}

export function connectSocket(store, publicMode = false) {
  if (typeof window === 'undefined') return
  if (!publicMode && !getToken()) return
  if (socket) return
  stopped = false
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
  const token = getToken()
  const query = token ? `?token=${encodeURIComponent(token)}` : ''
  socket = new WebSocket(`${scheme}://${window.location.host}/ws${query}`)
  socket.onopen = () => { retry = 0 }
  socket.onmessage = (event) => {
    try {
      const message = JSON.parse(event.data)
      if (message.type === 'state.snapshot' && message.payload) {
        store.hydrateSnapshot?.(message.payload)
      }
    } catch {
      // ignore malformed frames
    }
  }
  socket.onclose = () => {
    socket = null
    if (stopped) return
    const delay = Math.min(8000, 500 * 2 ** retry++)
    window.setTimeout(() => connectSocket(store, publicMode), delay)
  }
  socket.onerror = () => socket?.close()
}

export function disconnectSocket() {
  stopped = true
  if (socket) {
    socket.close()
    socket = null
  }
}
