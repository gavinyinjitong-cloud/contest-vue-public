<script setup>
import { computed } from 'vue'
import { ArrowRight, Medal, Trophy } from '@lucide/vue'

const props = defineProps({
  settlement: { type: Object, required: true },
  remaining: { type: Number, default: 0 },
  theme: { type: String, default: 'light' },
  canSkip: { type: Boolean, default: false },
  applied: { type: Boolean, default: false },
})
const emit = defineEmits(['skip'])

const rows = computed(() => props.settlement.rows || [])
const final = computed(() => props.settlement.final)
const title = computed(() => (final.value ? '最终成绩' : `${props.settlement.stageName} · 结算`))
</script>

<template>
  <div class="settle" :class="`theme-${theme}`">
    <div class="settle-head">
      <span class="kicker">{{ final ? 'FINAL RESULT' : 'ROUND RESULT' }}</span>
      <h2>{{ title }}</h2>
      <p>{{ final ? '金奖 / 银奖 / 铜奖已产生' : '按累计总分排序，末位淘汰' }}</p>
    </div>

    <div class="settle-list">
      <div
        v-for="row in rows"
        :key="row.teamId"
        class="settle-row"
        :class="{ 'is-out': row.out && !final, 'is-champion': row.award === '金奖', 'is-silver': row.award === '银奖' }"
      >
        <span class="rank num">{{ String(row.rank).padStart(2, '0') }}</span>
        <span class="name">{{ row.name }}</span>
        <span class="total num">{{ row.total == null ? '—' : row.total }}</span>
        <span class="state">
          <template v-if="row.award">
            <Medal v-if="row.award !== '金奖'" class="icon" />
            <Trophy v-else class="icon" />
            {{ row.award }}
          </template>
          <template v-else>{{ row.out ? '淘汰' : '晋级' }}</template>
        </span>
      </div>
    </div>

    <div class="settle-foot">
      <div class="next">
        <template v-if="!applied">
          <span>{{ final ? '比赛结束' : `即将进入：${settlement.nextName}` }}</span>
          <b class="num">{{ remaining }}s</b>
        </template>
        <template v-else>
          <span>{{ final ? '最终成绩已生成，等待主控公布' : `过渡画面：${settlement.nextName}` }}</span>
          <b class="num">等待推送</b>
        </template>
      </div>
      <button v-if="canSkip" type="button" class="skip" @click="emit('skip')">
        {{ applied ? (final ? '公布最终成绩' : '推送下一环节') : '结束结算展示' }}
        <ArrowRight class="icon" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.settle {
  width: min(920px, 100%);
  color: var(--ink);
}

.kicker {
  display: block;
  color: var(--gold);
  font-family: var(--font-num);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.22em;
}

.settle-head {
  text-align: center;
  margin-bottom: 20px;
}

.settle-head h2 {
  margin-top: 4px;
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.settle-head p {
  margin-top: 4px;
  color: var(--muted);
  font-size: 13px;
}

.settle-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.settle-row {
  display: grid;
  grid-template-columns: 56px minmax(0, 1fr) 96px 100px;
  align-items: center;
  gap: 10px;
  min-height: 56px;
  padding: 0 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}

.settle-row.is-out {
  opacity: 0.62;
  background: var(--surface-soft);
}

.settle-row.is-champion {
  border-color: rgb(169 118 34 / 0.38);
  background: linear-gradient(90deg, var(--gold-soft), var(--surface));
}

.settle-row.is-silver {
  border-color: rgb(23 69 92 / 0.22);
  background: linear-gradient(90deg, var(--brand-soft), var(--surface));
}

.rank {
  color: var(--muted);
  font-size: 14px;
}

.name {
  font-size: 16px;
  font-weight: 600;
}

.total {
  text-align: right;
  font-size: 19px;
  font-weight: 600;
  color: var(--brand);
}

.state {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 5px;
  color: var(--muted);
  font-size: 13px;
}

.state .icon {
  width: 15px;
  height: 15px;
  color: var(--gold);
}

.is-out .state {
  color: var(--red);
}

.is-champion .state {
  color: var(--gold);
  font-weight: 600;
}

.settle-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.next {
  display: flex;
  align-items: baseline;
  gap: 12px;
  color: var(--muted);
  font-size: 13px;
}

.next b {
  color: var(--teal);
  font-size: 24px;
}

.skip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 0 14px;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  background: var(--surface);
  color: var(--ink);
}

.skip .icon {
  width: 15px;
  height: 15px;
}

/* 大屏主题 */
.theme-dark {
  color: #eaf4f7;
}

.theme-dark .kicker {
  color: #e0b15c;
}

.theme-dark .settle-head h2 {
  color: #fff;
  font-size: clamp(30px, 3vw, 48px);
}

.theme-dark .settle-head p {
  color: #9db8c2;
}

.theme-dark .settle-row {
  border-color: rgb(140 190 205 / 0.18);
  background: rgb(18 42 55 / 0.72);
}

.theme-dark .settle-row.is-out {
  background: rgb(12 30 40 / 0.5);
  opacity: 0.55;
}

.theme-dark .settle-row.is-champion {
  border-color: rgb(224 177 92 / 0.5);
  background: linear-gradient(90deg, rgb(224 177 92 / 0.18), rgb(18 42 55 / 0.7));
}

.theme-dark .settle-row.is-silver {
  border-color: rgb(140 190 205 / 0.35);
  background: linear-gradient(90deg, rgb(120 180 200 / 0.12), rgb(18 42 55 / 0.7));
}

.theme-dark .rank {
  color: #7e9aa5;
}

.theme-dark .name {
  color: #f1f9fb;
  font-size: clamp(16px, 1.3vw, 22px);
}

.theme-dark .total {
  color: #eaf4f7;
  font-size: clamp(18px, 1.5vw, 26px);
}

.theme-dark .state {
  color: #9db8c2;
}

.theme-dark .is-out .state {
  color: #e88e82;
}

.theme-dark .settle-foot {
  border-top-color: rgb(140 190 205 / 0.18);
}

.theme-dark .next {
  color: #9db8c2;
}

.theme-dark .next b {
  color: #54d6c4;
}

.theme-dark .skip {
  border-color: rgb(140 190 205 / 0.3);
  background: rgb(255 255 255 / 0.06);
  color: #dcecef;
}

@media (max-width: 640px) {
  .settle-row {
    grid-template-columns: 42px minmax(0, 1fr) 70px 78px;
    padding: 0 10px;
  }
}
</style>
