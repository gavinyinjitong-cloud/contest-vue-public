<script setup>
import { CheckCircle2, Info, X, AlertTriangle } from '@lucide/vue'
import { toastState, dismissToast } from '../ui/toast'

const icons = { success: CheckCircle2, error: AlertTriangle, info: Info }
</script>

<template>
  <div class="toast-host" aria-live="polite" aria-atomic="false">
    <TransitionGroup name="toast">
      <div v-for="item in toastState.items" :key="item.id" class="toast" :class="`is-${item.tone}`">
        <component :is="icons[item.tone] || Info" class="toast-icon" />
        <span>{{ item.message }}</span>
        <button type="button" class="toast-x" aria-label="关闭提示" @click="dismissToast(item.id)">
          <X />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-host {
  position: fixed;
  top: 84px;
  right: 24px;
  z-index: 120;
  display: flex;
  flex-direction: column;
  gap: 8px;
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 240px;
  max-width: 380px;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-left: 3px solid var(--brand-2);
  border-radius: 10px;
  background: var(--surface);
  color: var(--ink);
  box-shadow: var(--shadow);
  font-size: 13px;
  pointer-events: auto;
}

.toast.is-success {
  border-left-color: var(--green);
}

.toast.is-error {
  border-left-color: var(--red);
}

.toast-icon {
  width: 17px;
  height: 17px;
  flex: 0 0 auto;
  color: var(--brand-2);
}

.is-success .toast-icon {
  color: var(--green);
}

.is-error .toast-icon {
  color: var(--red);
}

.toast-x {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  margin-left: auto;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
}

.toast-x svg {
  width: 13px;
  height: 13px;
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 0.2s ease,
    transform 0.2s var(--ease);
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
