import { createRouter, createWebHistory, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { title: '登录', guestOnly: true },
  },
  {
    path: '/admin/setup',
    name: 'admin-setup',
    component: () => import('../views/AdminSetup.vue'),
    meta: { title: '赛事准备', requiresAuth: true, roles: ['host'] },
  },
  {
    path: '/admin/control',
    name: 'admin-control',
    component: () => import('../views/AdminControl.vue'),
    meta: { title: '赛事总控', requiresAuth: true, roles: ['host'] },
  },
  {
    path: '/judge',
    name: 'judge',
    component: () => import('../views/JudgeView.vue'),
    meta: { title: '裁判端', requiresAuth: true, roles: ['judge'] },
  },
  {
    path: '/player/tasks',
    name: 'player-tasks',
    component: () => import('../views/PlayerTasks.vue'),
    meta: { title: '我的任务', requiresAuth: true, roles: ['team'] },
  },
  {
    path: '/screen',
    name: 'screen',
    component: () => import('../views/ScreenView.vue'),
    meta: { title: '现场大屏' },
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('../views/Forbidden.vue'),
    meta: { title: '无权限', requiresAuth: true },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('../views/NotFound.vue'),
    meta: { title: '页面不存在' },
  },
]

const router = createRouter({
  // 单文件交互原型用 hash 路由，双击 file:// 也能正常切换页面；正式 B/S 构建仍用 history
  history: import.meta.env.VITE_SINGLE_FILE === '1' ? createWebHashHistory() : createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  auth.restore()
  auth.ensureValid()

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return auth.home
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return {
      path: '/login',
      query: to.fullPath && to.fullPath !== '/' ? { redirect: to.fullPath } : {},
    }
  }

  if (to.meta.roles && !auth.canAccess(to.meta.roles)) {
    return { path: '/403' }
  }

  return true
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · 设备技能 AI 挑战赛` : '设备技能 AI 挑战赛'
})

export default router
