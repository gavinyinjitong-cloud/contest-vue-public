import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './styles/base.css'
import { useCompetitionStore } from './stores/competition'
import { API_MODE } from './stores/auth'
import { installServerAdapter } from './api/serverAdapter'

const STORAGE_KEY = 'contest-vue:state:v1'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)

const store = useCompetitionStore(pinia)

if (API_MODE) {
  installServerAdapter(store)
} else {
  /* 本地持久化：刷新/换页不丢比赛进度。计时使用绝对时间戳。 */
  let lastRev = 0
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const data = JSON.parse(raw)
      if (data && typeof data.rev === 'number') {
        lastRev = data.rev
        store.$patch(data)
        store.now = Date.now()
      }
    }
  } catch (error) {
    console.warn('[contest] 本地状态读取失败，已使用初始 mock 数据', error)
  }

  if (!lastRev) lastRev = store.rev

  store.$subscribe(
    (mutation, state) => {
      if (state.rev === lastRev) return
      lastRev = state.rev
      try {
        const { now, ...persisted } = state
        localStorage.setItem(STORAGE_KEY, JSON.stringify(persisted))
      } catch (error) {
        console.warn('[contest] 本地状态写入失败', error)
      }
    },
    { detached: true },
  )

  store.$onAction(({ name, after }) => {
    if (name === 'tick') return
    after(() => {
      store.rev += 1
    })
  })

  window.addEventListener('storage', (event) => {
    if (event.key !== STORAGE_KEY || !event.newValue) return
    try {
      const data = JSON.parse(event.newValue)
      if (!data || typeof data.rev !== 'number' || data.rev <= lastRev) return
      lastRev = data.rev
      store.$patch(data)
      store.now = Date.now()
    } catch (error) {
      console.warn('[contest] 跨标签页同步失败', error)
    }
  })
}

if (import.meta.env.DEV) window.__contestStore = store

app.mount('#app')
