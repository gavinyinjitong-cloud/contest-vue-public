<script setup>
import { Check, Play, Timer } from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'

const props = defineProps({
  interactive: { type: Boolean, default: true },
})
const emit = defineEmits(['select'])
const store = useCompetitionStore()

function stateOf(index) {
  if (store.stageIndex === index) return 'current'
  if (store.stageIndex > index) return 'done'
  return 'todo'
}

function choose(index) {
  if (!props.interactive) return
  if (index === store.stageIndex) return
  emit('select', index)
}

function minutes(seconds) {
  return `${Math.round(seconds / 60)} 分钟`
}
</script>

<template>
  <div class="timeline" role="list" aria-label="比赛环节">
    <button
      v-for="(stage, index) in store.stages"
      :key="stage.key"
      type="button"
      class="step"
      :class="[`is-${stateOf(index)}`, { 'is-static': !interactive }]"
      role="listitem"
      :aria-current="store.stageIndex === index ? 'step' : undefined"
      @click="choose(index)"
    >
      <span class="step-index">
        <Check v-if="store.stageIndex > index" class="icon" />
        <Play v-else-if="store.stageIndex === index" class="icon" />
        <span v-else class="num">{{ String(index + 1).padStart(2, '0') }}</span>
      </span>
      <span class="step-text">
        <strong>{{ stage.short }}</strong>
        <small><Timer class="tiny" />{{ minutes(stage.duration) }}</small>
      </span>
    </button>
  </div>
</template>

<style scoped>
.timeline {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 8px;
  padding: 8px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  overflow-x: auto;
}

.step {
  position: relative;
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 118px;
  min-height: 58px;
  padding: 8px 10px;
  border: 1px solid transparent;
  border-radius: 10px;
  background: transparent;
  text-align: left;
  color: var(--muted);
  transition:
    background 0.16s var(--ease),
    color 0.16s var(--ease),
    border-color 0.16s var(--ease);
}

.step:not(.is-static):hover {
  background: var(--surface-soft);
  color: var(--ink-soft);
}

.step.is-current {
  background: linear-gradient(135deg, #17455c, #1e5a70);
  color: #fff;
  box-shadow: 0 8px 18px rgb(23 69 92 / 0.18);
}

.step.is-done {
  color: var(--green);
}

.step-index {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  flex: 0 0 auto;
  border: 1px solid var(--line-strong);
  border-radius: 50%;
  background: var(--surface-soft);
  font-size: 11px;
  font-weight: 600;
}

.is-current .step-index {
  border-color: rgb(255 255 255 / 0.4);
  background: rgb(255 255 255 / 0.12);
}

.is-done .step-index {
  border-color: transparent;
  background: var(--green-soft);
  color: var(--green);
}

.step-index .icon {
  width: 14px;
  height: 14px;
}

.step-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.step-text strong {
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}

.step-text small {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: currentColor;
  font-size: 10.5px;
  opacity: 0.7;
  white-space: nowrap;
}

.tiny {
  width: 11px;
  height: 11px;
}

@media (max-width: 1100px) {
  .timeline {
    grid-template-columns: repeat(7, 132px);
  }
}
</style>
