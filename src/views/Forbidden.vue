<script setup>
import { RouterLink, useRouter } from 'vue-router'
import { ArrowLeft, LogOut, MonitorUp, ShieldX } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { toast } from '../ui/toast'

const auth = useAuthStore()
const router = useRouter()

function goHome() {
  router.replace(auth.home || '/login')
}

function logout() {
  auth.logout()
  toast('已退出登录', 'info')
  router.replace('/login')
}
</script>

<template>
  <div class="forbidden">
    <div class="forbidden-card">
      <span class="icon-wrap"><ShieldX /></span>
      <p class="kicker">403 · FORBIDDEN</p>
      <h1>当前账号无权访问此页面</h1>
      <p class="subtle">
        <template v-if="auth.user">
          当前登录：{{ auth.user.name }}（{{ auth.user.roleLabel }} · {{ auth.user.username }}）。
          请返回本角色工作台，或退出后使用对应账号登录。
        </template>
        <template v-else>请先登录后再访问。</template>
      </p>

      <div class="actions">
        <button v-if="auth.user" type="button" class="btn btn-primary" @click="goHome">
          <ArrowLeft class="icon" />返回我的工作台
        </button>
        <button v-if="auth.user" type="button" class="btn" @click="logout">
          <LogOut class="icon" />退出登录
        </button>
        <RouterLink to="/screen" class="btn btn-ghost">
          <MonitorUp class="icon" />打开现场大屏
        </RouterLink>
      </div>

      <p class="hint">提示：主控、裁判、参赛队分别使用 host、judge1–5、team1–8 账号登录。</p>
    </div>
  </div>
</template>

<style scoped>
.forbidden {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background:
    radial-gradient(700px 420px at 50% 0%, rgb(178 70 58 / 0.08), transparent 65%),
    var(--bg);
}

.forbidden-card {
  width: min(560px, 100%);
  padding: 38px 34px 28px;
  border: 1px solid var(--line);
  border-radius: 20px;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  text-align: center;
}

.icon-wrap {
  display: grid;
  place-items: center;
  width: 64px;
  height: 64px;
  margin: 0 auto 10px;
  border-radius: 18px;
  background: var(--red-soft);
  color: var(--red);
}

.icon-wrap svg {
  width: 30px;
  height: 30px;
}

.kicker {
  color: var(--red);
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.22em;
}

h1 {
  margin-top: 5px;
  font-size: 23px;
  line-height: 1.4;
  font-weight: 600;
}

.subtle {
  max-width: 430px;
  margin: 10px auto 0;
  line-height: 1.75;
}

.actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 22px;
  flex-wrap: wrap;
}

.icon {
  width: 16px;
  height: 16px;
}

.hint {
  margin-top: 20px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
  color: var(--muted-2);
  font-size: 10.5px;
}

@media (max-width: 520px) {
  .forbidden-card {
    padding: 28px 20px 22px;
  }

  h1 {
    font-size: 20px;
  }
}
</style>
