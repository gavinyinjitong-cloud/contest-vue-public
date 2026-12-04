<script setup>
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import {
  ClipboardList,
  Radio,
  MonitorUp,
  ExternalLink,
  CircleDot,
  LogOut,
} from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'
import { useAuthStore } from '../stores/auth'
import { toast } from '../ui/toast'

defineProps({
  active: { type: String, default: 'setup' },
})

const store = useCompetitionStore()
const auth = useAuthStore()
const router = useRouter()

const adminNav = [
  { key: 'setup', label: '赛事准备', to: '/admin/setup', icon: ClipboardList },
  { key: 'control', label: '赛事总控', to: '/admin/control', icon: Radio },
]

const roleNav = [{ key: 'screen', label: '现场大屏', to: '/screen', icon: MonitorUp }]

const stageLabel = computed(() => (store.event.started ? store.stage.name : '比赛尚未开始'))
const aliveCount = computed(() => store.activeTeams.length)
const roleName = computed(() => {
  if (store.stage.key === 'break') return '中场休息'
  return store.event.started ? store.stage.short : '待开赛'
})

function logout() {
  auth.logout()
  toast('已退出登录', 'info')
  router.replace('/login')
}
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <img class="brand-pcitc" src="/logo-pcitc-white.png" alt="石化盈科 PCITC" />
        <div class="brand-text">
          <strong>{{ store.event.slogan }}</strong>
          <span>{{ store.event.name }} · 赛事工作台</span>
        </div>
      </div>

      <div class="top-right">
        <div class="live">
          <span class="live-dot" :class="{ 'is-live': store.event.started && !store.event.finished }"></span>
          <span>{{ store.event.finished ? '比赛结束' : store.event.started ? '比赛进行中' : '赛前准备' }}</span>
        </div>
        <span class="role-pill">{{ auth.user?.roleLabel || '主控 · 主持人' }}</span>
        <span class="account">{{ auth.user?.name || '刘成杰' }} · {{ auth.user?.username || 'host' }}</span>
        <button type="button" class="logout-button" @click="logout">
          <LogOut class="icon" />
          退出
        </button>
      </div>
    </header>

    <div class="workspace">
      <aside class="sidebar">
        <div class="nav-group">
          <p class="nav-label">赛事管理</p>
          <RouterLink
            v-for="item in adminNav"
            :key="item.key"
            :to="item.to"
            class="nav-link"
            :class="{ 'is-active': active === item.key }"
          >
            <component :is="item.icon" class="icon" />
            <span>{{ item.label }}</span>
          </RouterLink>
        </div>

        <div class="nav-group">
          <p class="nav-label">现场终端</p>
          <a
            v-for="item in roleNav"
            :key="item.key"
            :href="item.to"
            target="_blank"
            rel="noopener"
            class="nav-link is-external"
          >
            <component :is="item.icon" class="icon" />
            <span>{{ item.label }}</span>
            <ExternalLink class="external" />
          </a>
        </div>

        <p class="terminal-hint">裁判 / 队伍请使用各自账号在独立标签页或平板登录；大屏免登录。</p>

        <div class="event-card">
          <div class="event-card-head">
            <span class="event-badge"><CircleDot class="icon" /></span>
            <div>
              <strong>{{ stageLabel }}</strong>
              <span>{{ roleName }}</span>
            </div>
          </div>
          <div class="event-stats">
            <div>
              <b class="num">{{ aliveCount }}</b>
              <span>在赛队伍</span>
            </div>
            <div>
              <b class="num">{{ store.judges.length }}</b>
              <span>裁判</span>
            </div>
            <div>
              <b class="num">{{ store.stages.length }}</b>
              <span>环节</span>
            </div>
          </div>
          <div class="event-timer" v-if="store.event.started">
            <span>本环节剩余</span>
            <b class="num">{{ String(Math.floor(store.stageRemaining / 60)).padStart(2, '0') }}:{{ String(store.stageRemaining % 60).padStart(2, '0') }}</b>
          </div>
        </div>

        <p class="side-note">终端页面在新窗口打开，主控台可同时保留。</p>
      </aside>

      <main class="main">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  min-height: 68px;
  padding: 10px 24px;
  background:
    linear-gradient(90deg, rgb(255 255 255 / 0.04), transparent 45%),
    linear-gradient(135deg, #173f52, #102a37 70%);
  color: #f4f9fb;
  box-shadow: 0 10px 30px rgb(10 29 39 / 0.18);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.brand-pcitc {
  height: 32px;
  width: auto;
  max-width: 110px;
  object-fit: contain;
  flex: 0 0 auto;
}

.brand-divider {
  width: 1px;
  height: 26px;
  background: rgb(255 255 255 / 0.22);
  flex: 0 0 auto;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  flex: 0 0 auto;
  border-radius: 11px;
  background: #f7fbfc;
  border: 1px solid rgb(255 255 255 / 0.28);
  overflow: hidden;
}

.brand-mark img {
  width: 34px;
  height: 34px;
  object-fit: contain;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  min-width: 0;
}

.brand-text strong {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.06em;
}

.brand-text span {
  color: #bcd0d9;
  font-size: 11.5px;
  letter-spacing: 0.04em;
}

.top-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.live {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: #d3e2e8;
  font-size: 12px;
}

.live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #91a6b0;
}

.live-dot.is-live {
  background: #39d0a4;
  box-shadow: 0 0 0 4px rgb(57 208 164 / 0.16);
  animation: livePulse 2s ease-in-out infinite;
}

@keyframes livePulse {
  50% {
    box-shadow: 0 0 0 7px rgb(57 208 164 / 0.06);
  }
}

.role-pill {
  padding: 3px 10px;
  border: 1px solid rgb(255 255 255 / 0.2);
  border-radius: 999px;
  color: #e8f2f5;
  font-size: 12px;
}

.account {
  color: #a9c1cb;
  font-size: 11.5px;
  font-family: var(--font-num);
}

.logout-button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 30px;
  padding: 0 9px;
  border: 1px solid rgb(255 255 255 / 0.16);
  border-radius: 7px;
  background: rgb(255 255 255 / 0.05);
  color: #d7e6eb;
  font-size: 11px;
}

.logout-button:hover {
  background: rgb(255 255 255 / 0.1);
}

.logout-button .icon {
  width: 13px;
  height: 13px;
}

.workspace {
  flex: 1;
  display: grid;
  grid-template-columns: 232px minmax(0, 1fr);
  gap: 0;
  min-height: 0;
}

.sidebar {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding: 22px 14px 18px;
  background: #f8fafb;
  border-right: 1px solid var(--line);
}

.nav-group {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.nav-label {
  padding: 0 10px 6px;
  color: var(--muted-2);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.nav-link {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 42px;
  padding: 0 11px;
  border-radius: 9px;
  color: var(--ink-soft);
  font-size: 13.5px;
  text-decoration: none;
  transition:
    background 0.16s var(--ease),
    color 0.16s var(--ease);
}

.nav-link:hover {
  background: #eaf0f3;
  color: var(--brand);
  text-decoration: none;
}

.nav-link.is-active {
  background: linear-gradient(135deg, #17455c, #1d5a70);
  color: #fff;
  box-shadow: 0 8px 18px rgb(23 69 92 / 0.18);
}

.nav-link .icon {
  width: 17px;
  height: 17px;
  flex: 0 0 auto;
}

.nav-link .external {
  width: 13px;
  height: 13px;
  margin-left: auto;
  opacity: 0.45;
}

.event-card {
  margin-top: auto;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.event-card-head {
  display: flex;
  align-items: center;
  gap: 9px;
}

.event-badge {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: var(--teal-soft);
  color: var(--teal);
  flex: 0 0 auto;
}

.event-badge .icon {
  width: 16px;
  height: 16px;
}

.event-card-head strong {
  display: block;
  font-size: 12.5px;
  line-height: 1.35;
}

.event-card-head span {
  display: block;
  color: var(--muted);
  font-size: 11px;
}

.event-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.event-stats > div {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  border-right: 1px solid var(--line);
}

.event-stats > div:last-child {
  border-right: 0;
}

.event-stats b {
  font-size: 17px;
  font-weight: 600;
  color: var(--brand);
}

.event-stats span {
  color: var(--muted);
  font-size: 10px;
}

.event-timer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 11px;
}

.event-timer b {
  color: var(--teal);
  font-size: 16px;
}

.side-note {
  color: var(--muted-2);
  font-size: 10.5px;
  line-height: 1.5;
  padding: 0 4px;
}

.terminal-hint {
  padding: 10px 11px;
  border: 1px dashed var(--line-strong);
  border-radius: 9px;
  color: var(--muted);
  font-size: 10px;
  line-height: 1.6;
}

.main {
  min-width: 0;
  padding: 26px 30px 40px;
}

@media (max-width: 980px) {
  .workspace {
    grid-template-columns: 1fr;
  }

  .sidebar {
    flex-direction: row;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-right: 0;
    border-bottom: 1px solid var(--line);
    overflow-x: auto;
  }

  .nav-group {
    flex-direction: row;
  }

  .nav-label,
  .event-card,
  .side-note {
    display: none;
  }

  .nav-link {
    min-height: 38px;
    white-space: nowrap;
  }

  .main {
    padding: 18px 16px 30px;
  }
}
</style>
