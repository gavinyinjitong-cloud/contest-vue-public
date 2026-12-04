<script setup>
import { nextTick, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  AlertCircle,
  ArrowRight,
  Crown,
  Eye,
  EyeOff,
  Gavel,
  LockKeyhole,
  MonitorUp,
  ShieldCheck,
  Sparkles,
  UserRound,
  Users,
} from '@lucide/vue'
import { useAuthStore, API_MODE } from '../stores/auth'
import { DEMO_GROUPS } from '../data/accounts'
import { toast } from '../ui/toast'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const form = reactive({ username: '', password: '' })
const error = ref('')
const loading = ref(false)
const showPassword = ref(false)
const usernameInput = ref(null)
const passwordInput = ref(null)
const quickLoading = ref('')

const quickRoles = [
  { key: 'host', label: '主控', note: '赛事准备 / 总控', icon: Crown, username: 'host', password: 'demo123', home: '/admin/setup' },
  { key: 'judge', label: '裁判', note: '独立三维评分', icon: Gavel, username: 'judge1', password: 'demo123', home: '/judge' },
  { key: 'team', label: '选手', note: '盲盒抽题 / 作答', icon: Users, username: 'team1', password: 'demo123', home: '/player/tasks' },
  { key: 'screen', label: '大屏', note: '免登录只读', icon: MonitorUp, home: '/screen' },
]

function resolveRedirect() {
  const raw = String(route.query.redirect || '')
  if (!raw.startsWith('/') || raw.startsWith('//')) return auth.home
  const resolved = router.resolve(raw)
  if (!resolved.name || resolved.name === 'login' || resolved.name === 'not-found') return auth.home
  if (resolved.meta?.roles && !resolved.meta.roles.includes(auth.role)) return auth.home
  return raw
}

async function submit() {
  error.value = ''
  if (!form.username.trim() || !form.password) {
    error.value = '请输入账号和密码'
    return
  }
  loading.value = true
  await new Promise((resolve) => window.setTimeout(resolve, 180))
  const result = await auth.login(form.username, form.password)
  loading.value = false
  if (!result.ok) {
    error.value = result.error
    await nextTick()
    if (!form.username.trim()) usernameInput.value?.focus()
    else passwordInput.value?.focus()
    return
  }
  toast(`欢迎，${auth.displayName}`, 'success')
  router.replace(resolveRedirect())
}

function quickFill(group) {
  form.username = group.accounts[0]
  form.password = group.password
  error.value = ''
  nextTick(() => passwordInput.value?.focus())
}

async function quickLogin(role) {
  error.value = ''
  if (role.key === 'screen') {
    router.push('/screen')
    return
  }
  quickLoading.value = role.key
  await new Promise((resolve) => window.setTimeout(resolve, 160))
  const result = await auth.login(role.username, role.password)
  quickLoading.value = ''
  if (!result.ok) {
    error.value = result.error
    return
  }
  toast(`欢迎，${auth.displayName}`, 'success')
  router.replace(role.home)
}
</script>

<template>
  <div class="login-page">
    <section class="login-art">
      <div class="art-glow art-glow-a"></div>
      <div class="art-glow art-glow-b"></div>

      <div class="art-top">
        <img class="art-pcitc" src="/logo-pcitc-white.png" alt="石化盈科 PCITC" />
        <div>
          <strong>四时有序 · 成长有节</strong>
          <span>设备技能 AI 挑战赛 · 赛事工作台</span>
        </div>
      </div>

      <div class="art-main">
        <p class="kicker">DEVICE SKILL · AI CHALLENGE</p>
        <h1>赛事工作台</h1>
        <p class="art-desc">一个账号，进入对应终端。主控推进赛程，裁判独立评分，队伍完成作答，大屏实时呈现。</p>

        <div class="role-grid">
          <div><b class="num">8</b><span>参赛队伍</span></div>
          <div><b class="num">5</b><span>裁判席</span></div>
          <div><b class="num">7</b><span>比赛环节</span></div>
        </div>

        <ul class="art-points">
          <li><ShieldCheck />按角色隔离页面与操作权限</li>
          <li><Sparkles />总控、裁判、队伍、大屏独立终端</li>
          <li><MonitorUp />现场大屏免登录，只读展示</li>
        </ul>
      </div>

      <p class="art-foot">镇海炼化 · 青年夜校设备技能 AI 挑战赛</p>
    </section>

    <section class="login-panel">
      <form class="login-card" @submit.prevent="submit">
        <p class="kicker">WORKSPACE LOGIN</p>
        <h2>登录赛事工作台</h2>
        <p class="sub">使用现场分配账号登录，系统会按角色进入对应页面。</p>

        <div class="quick-login">
          <div class="quick-login-head">
            <span>四类终端 · 快捷登录</span>
            <small>演示账号一键进入</small>
          </div>
          <div class="quick-grid">
            <button
              v-for="role in quickRoles"
              :key="role.key"
              type="button"
              class="quick-role"
              :class="{ 'is-active': quickLoading === role.key }"
              :disabled="!!quickLoading"
              @click="quickLogin(role)"
            >
              <component :is="role.icon" class="quick-icon" />
              <span>
                <b>{{ role.label }}</b>
                <small>{{ role.note }}</small>
              </span>
              <ArrowRight class="quick-arrow" />
            </button>
          </div>
        </div>

        <label class="field">
          <span class="field-label">账号</span>
          <span class="input-wrap">
            <UserRound class="input-icon" />
            <input
              ref="usernameInput"
              v-model="form.username"
              class="login-input"
              type="text"
              autocomplete="username"
              placeholder="host / judge1 / team1"
              :aria-invalid="!!error"
              @input="error = ''"
            />
          </span>
        </label>

        <label class="field">
          <span class="field-label">密码</span>
          <span class="input-wrap">
            <LockKeyhole class="input-icon" />
            <input
              ref="passwordInput"
              v-model="form.password"
              class="login-input"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
              placeholder="请输入密码"
              :aria-invalid="!!error"
              @input="error = ''"
            />
            <button
              type="button"
              class="eye-button"
              :aria-label="showPassword ? '隐藏密码' : '显示密码'"
              @click="showPassword = !showPassword"
            >
              <component :is="showPassword ? EyeOff : Eye" />
            </button>
          </span>
        </label>

        <p v-if="error" class="login-error" role="alert">
          <AlertCircle />
          {{ error }}
        </p>

        <button type="submit" class="btn btn-primary btn-lg login-submit" :disabled="loading">
          {{ loading ? '正在登录…' : '登 录' }}
          <ArrowRight v-if="!loading" class="icon" />
        </button>

        <div class="login-links">
          <RouterLink to="/screen">现场大屏免登录进入</RouterLink>
          <span>·</span>
          <span>忘记密码请联系主控</span>
        </div>

        <details class="demo-box">
          <summary>查看演示账号</summary>
          <div class="demo-list">
            <div v-for="group in DEMO_GROUPS" :key="group.label" class="demo-row">
              <div>
                <b>{{ group.label }}</b>
                <span>{{ group.note }}</span>
              </div>
              <code v-if="group.accounts.length">{{ group.accounts[0] }}{{ group.accounts.length > 1 ? ` … ${group.accounts[group.accounts.length - 1]}` : '' }} / {{ group.password }}</code>
              <code v-else>免登录</code>
              <button v-if="group.accounts.length" type="button" class="demo-fill" @click="quickFill(group)">填入</button>
            </div>
          </div>
        </details>

        <p class="security-note">
          {{ API_MODE ? '账号由服务端 JWT 鉴权，默认密码仅用于彩排，正式比赛前请修改。' : '当前为本地 mock 登录，账号密码随前端下发，仅用于流程演示。正式比赛必须接入后端鉴权并修改默认密码。' }}
        </p>
      </form>

      <p class="login-foot">设备技能 AI 挑战赛 · 2026</p>
    </section>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(420px, 0.95fr);
  background: var(--bg);
}

.login-art {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 100vh;
  padding: 38px 52px 30px;
  background:
    linear-gradient(160deg, rgb(9 28 38 / 0.92), rgb(10 29 39 / 0.98)),
    #0a1d27;
  color: #eaf4f7;
  overflow: hidden;
}

.art-glow {
  position: absolute;
  width: 620px;
  height: 620px;
  border-radius: 50%;
  filter: blur(90px);
  pointer-events: none;
}

.art-glow-a {
  top: -300px;
  left: -180px;
  background: radial-gradient(circle, rgb(44 138 135 / 0.35), transparent 65%);
}

.art-glow-b {
  right: -260px;
  bottom: -320px;
  background: radial-gradient(circle, rgb(169 118 34 / 0.25), transparent 65%);
}

.art-top,
.art-main,
.art-foot {
  position: relative;
  z-index: 1;
}

.art-top {
  display: flex;
  align-items: center;
  gap: 12px;
}

.art-logo {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: #f7fbfc;
  overflow: hidden;
}

.art-logo img {
  width: 36px;
  height: 36px;
  object-fit: contain;
}

.art-top strong {
  display: block;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.art-top span {
  display: block;
  color: #a9c3cd;
  font-size: 11px;
  letter-spacing: 0.04em;
}

.art-main {
  max-width: 560px;
  margin: 0 0 auto;
  padding-top: 8vh;
}

.kicker {
  color: #d8a657;
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.24em;
}

.art-main h1 {
  margin-top: 8px;
  font-size: clamp(44px, 5vw, 72px);
  font-weight: 600;
  letter-spacing: 0.08em;
  line-height: 1.15;
}

.art-desc {
  max-width: 480px;
  margin-top: 14px;
  color: #a9c3cd;
  font-size: 14px;
  line-height: 1.85;
}

.role-grid {
  display: flex;
  gap: 0;
  margin-top: 32px;
}

.role-grid > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 100px;
  padding: 0 24px;
  border-left: 1px solid rgb(140 190 205 / 0.18);
}

.role-grid > div:first-child {
  padding-left: 0;
  border-left: 0;
}

.role-grid b {
  color: #54d6c4;
  font-size: 30px;
  line-height: 1;
}

.role-grid span {
  color: #8fa9b4;
  font-size: 10.5px;
}

.art-points {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-top: 30px;
  color: #b6ccd5;
  font-size: 12.5px;
}

.art-points li {
  display: flex;
  align-items: center;
  gap: 8px;
}

.art-points svg {
  width: 15px;
  height: 15px;
  color: #d8a657;
  flex: 0 0 auto;
}

.art-foot {
  margin-top: 30px;
  color: #5e7a86;
  font-size: 10.5px;
  letter-spacing: 0.05em;
}

.login-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 32px;
  background:
    radial-gradient(520px 320px at 100% 0%, rgb(15 116 114 / 0.07), transparent 65%),
    var(--bg);
}

.login-card {
  width: min(430px, 100%);
  padding: 30px 30px 22px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  box-shadow: 0 24px 60px rgb(14 38 50 / 0.1);
}

.login-card h2 {
  margin-top: 4px;
  font-size: 25px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.login-card .sub {
  margin: 5px 0 20px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.6;
}

.login-card .field {
  margin-bottom: 14px;
}

.input-wrap {
  position: relative;
  display: block;
}

.input-icon {
  position: absolute;
  left: 13px;
  top: 50%;
  width: 17px;
  height: 17px;
  transform: translateY(-50%);
  color: var(--muted-2);
  pointer-events: none;
}

.login-input {
  width: 100%;
  min-height: 48px;
  padding: 10px 42px 10px 40px;
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  background: var(--surface);
  color: var(--ink);
  font-size: 14px;
  transition:
    border-color 0.16s var(--ease),
    box-shadow 0.16s var(--ease);
}

.login-input:focus {
  outline: none;
  border-color: var(--teal);
  box-shadow: 0 0 0 3px rgb(15 116 114 / 0.12);
}

.login-input[aria-invalid='true'] {
  border-color: var(--red);
}

.eye-button {
  position: absolute;
  right: 7px;
  top: 50%;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  transform: translateY(-50%);
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
}

.eye-button:hover {
  background: var(--surface-mute);
}

.eye-button svg {
  width: 16px;
  height: 16px;
}

.login-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 2px 0 12px;
  padding: 8px 10px;
  border: 1px solid rgb(178 70 58 / 0.2);
  border-radius: 8px;
  background: var(--red-soft);
  color: var(--red);
  font-size: 12px;
}

.login-error svg {
  width: 14px;
  height: 14px;
  flex: 0 0 auto;
}

.login-submit {
  width: 100%;
  margin-top: 4px;
}

.login-links {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  margin-top: 14px;
  color: var(--muted);
  font-size: 11px;
}

.login-links a {
  color: var(--teal);
  font-weight: 500;
}

.demo-box {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
}

.demo-box summary {
  color: var(--muted);
  font-size: 11px;
  cursor: pointer;
  user-select: none;
}

.demo-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-top: 10px;
}

.demo-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 8px;
  padding: 7px 9px;
  border-radius: 8px;
  background: var(--surface-soft);
}

.demo-row b {
  display: block;
  font-size: 11px;
  font-weight: 600;
}

.demo-row span {
  display: block;
  color: var(--muted);
  font-size: 9.5px;
}

.demo-row code {
  color: var(--ink-soft);
  font-family: var(--font-num);
  font-size: 10px;
  white-space: nowrap;
}

.demo-fill {
  min-height: 26px;
  padding: 0 8px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--brand);
  font-size: 10px;
}

.security-note {
  margin-top: 14px;
  color: var(--muted-2);
  font-size: 9.5px;
  line-height: 1.6;
}

.login-foot {
  margin-top: 18px;
  color: var(--muted-2);
  font-size: 10px;
  letter-spacing: 0.06em;
}

@media (max-width: 980px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .login-art {
    min-height: auto;
    padding: 22px 24px 26px;
  }

  .art-main {
    padding-top: 26px;
  }

  .art-main h1 {
    font-size: 38px;
  }

  .art-points,
  .art-foot {
    display: none;
  }

  .login-panel {
    min-height: auto;
    padding: 22px 16px 36px;
  }
}

@media (max-width: 560px) {
  .login-card {
    padding: 22px 18px 18px;
  }

  .role-grid > div {
    min-width: 0;
    flex: 1;
    padding: 0 12px;
  }

  .demo-row {
    grid-template-columns: 1fr auto;
  }

  .demo-row code {
    grid-column: 1;
  }

  .demo-fill {
    grid-row: 1 / span 2;
    grid-column: 2;
  }
}

.art-logo-divider {
  width: 1px;
  height: 30px;
  background: rgb(255 255 255 / 0.25);
  flex: 0 0 auto;
}

.art-pcitc {
  width: auto;
  height: 40px;
  max-width: 130px;
  object-fit: contain;
  flex: 0 0 auto;
}

.quick-login {
  margin: 0 0 18px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface-mute, #f4f8fa);
}

.quick-login-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 9px;
}

.quick-login-head span {
  color: var(--ink);
  font-size: 12px;
  font-weight: 600;
}

.quick-login-head small {
  color: var(--muted);
  font-size: 10px;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.quick-role {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 56px;
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
  color: var(--ink);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, background 0.16s ease, transform 0.16s ease;
}

.quick-role:hover {
  border-color: var(--brand);
  background: var(--brand-soft);
  transform: translateY(-1px);
}

.quick-role:disabled {
  cursor: wait;
  opacity: 0.7;
}

.quick-role.is-active {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.quick-icon {
  width: 19px;
  height: 19px;
  flex: 0 0 auto;
  color: var(--brand);
}

.quick-role > span {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.quick-role b {
  font-size: 12.5px;
  font-weight: 600;
}

.quick-role small {
  color: var(--muted);
  font-size: 10px;
  white-space: nowrap;
}

.quick-arrow {
  width: 14px;
  height: 14px;
  margin-left: auto;
  flex: 0 0 auto;
  color: #9fb3c0;
}
</style>
