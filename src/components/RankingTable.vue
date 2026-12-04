<script setup>
import { computed } from 'vue'
import { Trophy } from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'

const props = defineProps({
  limit: { type: Number, default: 0 },
  compact: { type: Boolean, default: false },
  title: { type: String, default: '实时排名' },
  showLink: { type: Boolean, default: false },
})
const store = useCompetitionStore()

const isFinal = computed(() => store.stageIndex >= 5 || store.event.finished)

const rows = computed(() => {
  const list = store.event.finished ? store.finalRanking : store.ranking
  return props.limit > 0 ? list.slice(0, props.limit) : list
})

const columns = computed(() => {
  if (isFinal.value) {
    return [
      { key: 'rush2', label: '抢答竞速' },
      { key: 'practical', label: '实操' },
    ]
  }
  return [
    { key: 'must', label: '必答' },
    { key: 'rush1', label: '抢答' },
    { key: 'case', label: '案例' },
    { key: 'practice', label: '实践' },
  ]
})

const maxTotal = computed(() => Math.max(1, ...rows.value.map((r) => r.total)))
</script>

<template>
  <section class="panel rank-panel" :class="{ 'is-compact': compact }">
    <div class="panel-head">
      <div class="row">
        <Trophy class="head-icon" />
        <h2>{{ title }}</h2>
      </div>
      <span class="subtle">{{ store.event.finished ? '最终成绩' : `${store.activeTeams.length} 支在赛队伍` }}</span>
    </div>
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th class="rank-col">排名</th>
            <th>队伍</th>
            <th v-for="col in columns" :key="col.key" class="right score-col">{{ col.label }}</th>
            <th class="right total-col">总分</th>
            <th v-if="showLink || store.event.finished" class="award-col">奖项</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.team.id" :class="{ 'is-top': row.rank === 1 }">
            <td class="rank-col">
              <span class="rank-badge" :class="{ 'is-first': row.rank === 1 }">{{ String(row.rank).padStart(2, '0') }}</span>
            </td>
            <td>
              <div class="team-cell">
                <span class="team-dot">{{ row.team.no }}</span>
                <div>
                  <strong>{{ row.team.name }}</strong>
                  <small v-if="row.total > 0" class="bar"><i :style="{ width: `${Math.max(4, (row.total / maxTotal) * 100)}%` }"></i></small>
                </div>
              </div>
            </td>
            <td v-for="col in columns" :key="col.key" class="right num score-col">
              {{ store.stageScore(col.key, row.team.id) || '—' }}
            </td>
            <td class="right total-col"><b class="num">{{ row.total }}</b></td>
            <td v-if="showLink || store.event.finished" class="award-col">
              <span v-if="row.team.award" class="tag" :class="row.team.award === '金奖' ? 'is-warn' : row.team.award === '银奖' ? 'is-info' : 'is-danger'">
                {{ row.team.award }}
              </span>
              <span v-else class="subtle">—</span>
            </td>
          </tr>
          <tr v-if="!rows.length">
            <td :colspan="columns.length + 4" class="empty-cell">暂无排名数据</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.head-icon {
  width: 17px;
  height: 17px;
  color: var(--gold);
}

.rank-col {
  width: 58px;
}

.score-col {
  width: 70px;
  color: var(--ink-soft);
}

.total-col {
  width: 78px;
}

.award-col {
  width: 86px;
}

.rank-badge {
  display: inline-grid;
  place-items: center;
  min-width: 30px;
  height: 26px;
  padding: 0 6px;
  border-radius: 7px;
  background: var(--surface-mute);
  color: var(--muted);
  font-family: var(--font-num);
  font-size: 12px;
}

.rank-badge.is-first {
  background: var(--gold-soft);
  color: var(--gold);
}

.team-cell {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 150px;
}

.team-dot {
  display: grid;
  place-items: center;
  width: 27px;
  height: 27px;
  flex: 0 0 auto;
  border-radius: 8px;
  background: var(--brand-soft);
  color: var(--brand);
  font-family: var(--font-num);
  font-size: 11px;
  font-weight: 600;
}

.team-cell strong {
  display: block;
  font-size: 13px;
  font-weight: 600;
}

.bar {
  display: block;
  width: 110px;
  height: 3px;
  margin-top: 4px;
  border-radius: 99px;
  background: var(--surface-mute);
  overflow: hidden;
}

.bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--teal), #75b8b0);
}

.total-col b {
  font-size: 16px;
  color: var(--brand);
}

.is-top .total-col b {
  color: var(--gold);
}

.empty-cell {
  padding: 30px;
  text-align: center;
  color: var(--muted);
}

.is-compact :deep(td) {
  padding-top: 8px;
  padding-bottom: 8px;
}

.is-compact .bar {
  display: none;
}

@media (max-width: 700px) {
  .score-col {
    display: none;
  }
}
</style>
