import { reactive } from 'vue'

export const toastState = reactive({ items: [] })

let seed = 0

export function toast(message, tone = 'info', duration = 2600) {
  const id = ++seed
  toastState.items.push({ id, message, tone })
  window.setTimeout(() => {
    const index = toastState.items.findIndex((item) => item.id === id)
    if (index >= 0) toastState.items.splice(index, 1)
  }, duration)
}

export function dismissToast(id) {
  const index = toastState.items.findIndex((item) => item.id === id)
  if (index >= 0) toastState.items.splice(index, 1)
}
