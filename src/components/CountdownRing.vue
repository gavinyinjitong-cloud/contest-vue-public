<script setup>
import { computed } from 'vue'

const props = defineProps({
  seconds: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
  label: { type: String, default: '' },
  size: { type: Number, default: 180 },
  tone: { type: String, default: 'teal' },
  showTotal: { type: Boolean, default: false },
  mode: { type: String, default: 'time' },
})

const safeTotal = computed(() => Math.max(1, props.total || props.seconds || 1))
const ratio = computed(() => Math.max(0, Math.min(1, props.seconds / safeTotal.value)))
const circumference = computed(() => 2 * Math.PI * 41)
const dashOffset = computed(() => circumference.value * (1 - ratio.value))
const low = computed(() => props.mode !== 'count' && props.seconds <= 30)
const numberSize = computed(() => `${Math.round(props.size * 0.2)}px`)

const text = computed(() => {
  if (props.mode === 'count') return `${Math.min(Math.max(0, props.seconds), safeTotal.value)}/${safeTotal.value}`
  const s = Math.max(0, props.seconds)
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
})
</script>

<template>
  <div
    class="ring"
    :class="[`tone-${tone}`, { 'is-low': low }]"
    :style="{ width: `${size}px`, height: `${size}px`, '--ring-number': numberSize }"
    role="timer"
    :aria-label="`${label} ${text}`"
  >
    <svg :width="size" :height="size" viewBox="0 0 100 100" aria-hidden="true">
      <circle class="ring-track" cx="50" cy="50" r="41" />
      <circle
        class="ring-bar"
        cx="50"
        cy="50"
        r="41"
        :stroke-dasharray="circumference"
        :stroke-dashoffset="dashOffset"
      />
    </svg>
    <div class="ring-content" :class="{ 'is-count': mode === 'count' }">
      <b class="num">{{ text }}</b>
      <small v-if="label">{{ label }}</small>
      <span v-if="showTotal" class="ring-total">共 {{ Math.round(total / 60) }} 分钟</span>
    </div>
  </div>
</template>

<style scoped>
.ring {
  position: relative;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  color: var(--teal);
}

.ring svg {
  position: absolute;
  inset: 0;
  transform: rotate(-90deg);
}

.ring-track,
.ring-bar {
  fill: none;
  stroke-width: 7;
}

.ring-track {
  stroke: rgb(15 116 114 / 0.1);
}

.ring-bar {
  stroke: currentColor;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.8s linear;
}

.ring-content {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  text-align: center;
}

.ring-content.is-count b {
  font-size: calc(var(--ring-number) * 0.82);
}

.ring-content b {
  font-size: var(--ring-number);
  font-weight: 600;
  letter-spacing: 0.03em;
  line-height: 1;
  color: var(--ink);
}

.ring-content small {
  color: var(--muted);
  font-size: 11px;
}

.ring-total {
  color: var(--muted-2);
  font-size: 10px;
}

.ring.is-low {
  color: var(--red);
}

.ring.is-low .ring-content b {
  color: var(--red);
}

.tone-gold {
  color: var(--gold);
}

.tone-gold .ring-track {
  stroke: rgb(169 118 34 / 0.14);
}

.tone-screen {
  color: #54d6c4;
}

.tone-screen .ring-track {
  stroke: rgb(84 214 196 / 0.14);
}

.tone-screen .ring-content b {
  color: #f3fafb;
}

.tone-screen .ring-content small,
.tone-screen .ring-total {
  color: #9db8c2;
}
</style>
