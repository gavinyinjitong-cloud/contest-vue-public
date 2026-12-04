<script setup>
import { RouterLink } from 'vue-router'
import { Compass } from '@lucide/vue'
</script>

<template>
  <div class="not-found">
    <span class="icon-wrap"><Compass /></span>
    <p class="code num">404</p>
    <h1>页面不存在</h1>
    <p class="subtle">请检查地址，或返回赛事准备页。</p>
    <RouterLink to="/admin/setup" class="btn btn-primary">返回赛事准备</RouterLink>
  </div>
</template>

<style scoped>
.not-found {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 30px;
  text-align: center;
}

.icon-wrap {
  display: grid;
  place-items: center;
  width: 62px;
  height: 62px;
  border-radius: 18px;
  background: var(--brand-soft);
  color: var(--brand);
}

.icon-wrap svg {
  width: 28px;
  height: 28px;
}

.code {
  margin-top: 8px;
  color: var(--gold);
  font-size: 42px;
  font-weight: 600;
  line-height: 1;
}

h1 {
  font-size: 22px;
}

.not-found .btn {
  margin-top: 12px;
}
</style>
