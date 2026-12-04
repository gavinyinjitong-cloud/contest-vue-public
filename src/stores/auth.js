import { defineStore } from 'pinia'
import { ACCOUNTS, toSessionUser } from '../data/accounts'
import { apiFetch } from '../api/http'

const SESSION_KEY = 'contest-vue:session:v1'
export const API_MODE = import.meta.env.VITE_DATA_MODE === 'api'
const SESSION_TTL = 12 * 60 * 60 * 1000

function readSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY)
    if (!raw) return null
    const data = JSON.parse(raw)
    if (!data || typeof data.username !== 'string' || typeof data.expiresAt !== 'number') return null
    if (data.expiresAt <= Date.now()) return null
    const account = ACCOUNTS.find((item) => item.username === data.username)
    if (!account) return null
    return {
      ...toSessionUser(account),
      loginAt: data.loginAt || Date.now(),
      expiresAt: data.expiresAt,
    }
  } catch (error) {
    console.warn('[auth] 会话读取失败', error)
    return null
  }
}

function writeSession(user) {
  try {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(user))
  } catch (error) {
    console.warn('[auth] 会话写入失败', error)
  }
}

function clearSession() {
  try {
    sessionStorage.removeItem(SESSION_KEY)
  } catch {
    // ignore
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    restored: false,
  }),

  getters: {
    isAuthenticated: (state) => !!state.user,
    role: (state) => state.user?.role || '',
    home: (state) => state.user?.home || '/login',
    displayName: (state) => state.user?.name || '',
    username: (state) => state.user?.username || '',
  },

  actions: {
    restore() {
      if (this.restored) return this.user
      this.restored = true
      const user = readSession()
      if (user) {
        this.user = user
      } else {
        clearSession()
      }
      return this.user
    },

    ensureValid() {
      if (!this.user) return false
      if (this.user.expiresAt && this.user.expiresAt <= Date.now()) {
        this.logout()
        return false
      }
      return true
    },

    async login(username, password) {
      const normalized = String(username || '').trim()
      const pass = String(password || '')
      if (!normalized || !pass) {
        return { ok: false, error: '请输入账号和密码' }
      }
      if (API_MODE) {
        try {
          const result = await apiFetch('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username: normalized, password: pass }),
            skipAuth: true,
          })
          const now = Date.now()
          const role = result.user.role
          const roleLabel = role === 'host' ? '主控 · 主持人' : role === 'judge' ? '裁判' : '参赛队'
          const user = {
            username: result.user.username,
            role,
            roleLabel,
            name: result.user.name,
            judgeId: result.user.judgeId || '',
            teamId: result.user.teamId || '',
            org: result.user.org || '',
            home: role === 'host' ? '/admin/setup' : role === 'judge' ? '/judge' : '/player/tasks',
            token: result.token,
            loginAt: now,
            expiresAt: now + SESSION_TTL,
          }
          this.user = user
          this.restored = true
          writeSession(user)
          return { ok: true, user }
        } catch (error) {
          return { ok: false, error: error.message || '登录失败' }
        }
      }
      const account = ACCOUNTS.find((item) => item.username.toLowerCase() === normalized.toLowerCase())
      if (!account || account.password !== pass) {
        return { ok: false, error: '账号或密码错误，请核对后重试' }
      }
      const now = Date.now()
      const user = {
        ...toSessionUser(account),
        loginAt: now,
        expiresAt: now + SESSION_TTL,
      }
      this.user = user
      this.restored = true
      writeSession(user)
      return { ok: true, user }
    },

    logout() {
      this.user = null
      this.restored = true
      clearSession()
    },

    canAccess(roles) {
      if (!roles || !roles.length) return true
      return roles.includes(this.role)
    },
  },
})
