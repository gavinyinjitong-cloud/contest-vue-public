<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import { useCompetitionStore } from './stores/competition'
import { useAuthStore, API_MODE } from './stores/auth'
import { bootstrapServer, disconnectSocket } from './api/serverSync'
import ToastHost from './components/ToastHost.vue'
import { toast } from './ui/toast'

const store = useCompetitionStore()
const auth = useAuthStore()
const route = useRoute()
const ready = ref(!API_MODE)
let timer = null

async function syncServer() {
  if (!API_MODE) return
  const publicScreen = route.path === '/screen'
  if (!auth.user && !publicScreen) {
    ready.value = true
    disconnectSocket()
    return
  }
  ready.value = false
  try {
    await bootstrapServer(store, publicScreen)
    ready.value = true
  } catch (error) {
    toast(error.message || '无法连接比赛服务', 'error')
    ready.value = true
  }
}

function handleVisibility() {
  // 无痕/多窗口测试时后台页会被浏览器节流，切回前台立即补拉最新状态
  if (!document.hidden && API_MODE) syncServer()
}

onMounted(() => {
  auth.restore()
  document.addEventListener('visibilitychange', handleVisibility)
  if (API_MODE) {
    syncServer()
    timer = window.setInterval(() => {
      store.now = Date.now() + (store.serverOffset || 0)
    }, 250)
  } else {
    store.now = Date.now()
    timer = window.setInterval(() => store.tick(), 200)
  }
})

watch(
  [() => auth.user?.token, () => route.path],
  () => syncServer(),
)

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleVisibility)
  if (timer) window.clearInterval(timer)
  disconnectSocket()
})
</script>

<template>
  <ToastHost />
  <div v-if="!ready" class="server-loading">
    <div class="server-loading-card">正在同步比赛状态…</div>
  </div>
  <RouterView v-slot="{ Component }">
    <Transition name="fade" mode="out-in">
      <component :is="Component" />
    </Transition>
  </RouterView>
</template>

<style scoped>
.server-loading {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: grid;
  place-items: center;
  background: rgb(238 245 248 / 0.82);
  backdrop-filter: blur(4px);
}

.server-loading-card {
  padding: 14px 22px;
  border: 1px solid #d7e2ea;
  border-radius: 12px;
  background: #fff;
  color: #36566b;
  font-size: 13px;
  box-shadow: 0 18px 40px rgb(14 38 50 / 0.12);
}
</style>
