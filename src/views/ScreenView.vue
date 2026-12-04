<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Box, Clock3, Expand, Minimize, Sparkles, Trophy } from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'
import { PRACTICAL_TASK, SCORE_DIMENSIONS } from '../data/mock'
import CountdownRing from '../components/CountdownRing.vue'

const store = useCompetitionStore()
const isFull = ref(false)
const realClock = ref('')
let clockTimer = null

function updateClock() {
  realClock.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
}

onMounted(() => {
  updateClock()
  clockTimer = window.setInterval(updateClock, 1000)
  document.addEventListener('fullscreenchange', onFullscreenChange)
})

onUnmounted(() => {
  if (clockTimer) window.clearInterval(clockTimer)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
})

function onFullscreenChange() {
  isFull.value = !!document.fullscreenElement
}

function toggleFullscreen() {
  if (document.fullscreenElement) {
    document.exitFullscreen?.()
  } else {
    document.documentElement.requestFullscreen?.()
  }
}

const stage = computed(() => store.stage)
const stageTitle = computed(() => stage.value.name.replace(/\s*·\s*/g, '·'))
const clock = computed(() => {
  const s = store.stageRemaining
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
})
const activeTeams = computed(() => store.activeTeams)
const rankingRows = computed(() => store.ranking)
const maxTotal = computed(() => Math.max(1, ...rankingRows.value.map((row) => row.total)))
const finalRows = computed(() => store.finalRows || [])
const settlementNextStage = computed(() => store.nextStage)
const transitionIsPeak = computed(() => !!store.settlement && settlementNextStage.value?.key === 'rush2')
const transitionTeams = computed(() => store.activeTeams.slice(0, 2))
const gold = computed(() => finalRows.value.find((row) => row.award === '金奖'))
const silver = computed(() => finalRows.value.filter((row) => row.award === '银奖'))
const bronze = computed(() => finalRows.value.filter((row) => row.award === '铜奖'))

const isOralStage = computed(() => ['case', 'practice'].includes(stage.value.key))
const oralRound = computed(() => (stage.value.key === 'case' ? store.case : store.practice))
const oralBoxCount = computed(() => (stage.value.key === 'case' ? 8 : 3))
const oralCurrent = computed(() => oralRound.value.current)
const oralQuestion = computed(() => {
  if (!oralCurrent.value) return null
  return stage.value.key === 'case'
    ? store.caseQuestionFor(oralCurrent.value)
    : store.practiceQuestionFor(oralCurrent.value)
})
const oralThinkLeft = computed(() => {
  const round = oralRound.value
  if (!round || round.phase !== 'thinking' || !round.thinkEndsAt) return 0
  return Math.max(0, Math.ceil((round.thinkEndsAt - store.now) / 1000))
})
const oralAnswerLeft = computed(() => {
  const round = oralRound.value
  if (!round || round.phase !== 'answering' || !round.answerEndsAt) return 0
  return Math.max(0, Math.ceil((round.answerEndsAt - store.now) / 1000))
})
const oralThinkPct = computed(() => {
  const round = oralRound.value
  if (!round || round.phase !== 'thinking' || !round.thinkEndsAt) return 0
  return Math.min(100, Math.max(0, (1 - (round.thinkEndsAt - store.now) / 60000) * 100))
})
const oralAnswerPct = computed(() => {
  const round = oralRound.value
  if (!round || round.phase !== 'answering' || !round.answerEndsAt) return 0
  return Math.min(100, Math.max(0, (1 - (round.answerEndsAt - store.now) / 300000) * 100))
})

const practicalTeams = computed(() => store.activeTeams)
const practicalCurrent = computed(() => store.practical.current)
const practicalQuestion = computed(() => PRACTICAL_TASK)
const practicalLeft = computed(() => store.practicalLeft)
const practicalStarted = computed(() => !!store.practical.startedAt)
const practicalConfirmed = computed(() => !!store.practical.confirmedAt)

const judgeTeam = computed(() => store.currentJudgeTeam)
const judgeTeamName = computed(() => (judgeTeam.value ? store.teamById(judgeTeam.value)?.name : ''))
const judgeQuestion = computed(() => {
  if (!judgeTeam.value) return null
  if (stage.value.key === 'case') return store.caseQuestionFor(judgeTeam.value)
  if (stage.value.key === 'practice') return store.practiceQuestionFor(judgeTeam.value)
  if (stage.value.key === 'practical') return PRACTICAL_TASK
  return null
})
const judgeCount = computed(() => (judgeTeam.value ? store.judgeCount(stage.value.key, judgeTeam.value) : 0))
const judgeAvg = computed(() => {
  if (!judgeTeam.value || judgeCount.value < 5) return null
  const avg = store.judgeAvg(stage.value.key, judgeTeam.value)
  return avg == null ? null : Math.round(avg * 10) / 10
})
const judgeDimAverages = computed(() => {
  if (!judgeTeam.value) return []
  return SCORE_DIMENSIONS.map((dim, index) => {
    const values = store.judges
      .map((judge) => store.judgeDims(stage.value.key, judgeTeam.value, judge.id)?.[index])
      .filter((value) => typeof value === 'number')
    return {
      ...dim,
      value: values.length ? Math.round((values.reduce((a, b) => a + b, 0) / values.length) * 10) / 10 : null,
      count: values.length,
    }
  })
})

const mustSubmitted = computed(() => store.mustSubmittedCount)
const caseSubmitted = computed(() => Object.keys(store.case.submitted).length)
const practiceSubmitted = computed(() => Object.keys(store.practice.submitted).length)
const practicalFinished = computed(() => Object.keys(store.practical.finished).length)

const stageSubmission = computed(() => {
  if (stage.value.key === 'must') return `已提交 ${mustSubmitted.value} / ${activeTeams.value.length} 队`
  if (stage.value.key === 'practice') return `已提交 ${practiceSubmitted.value} / ${store.practice.queue.length} 队`
  if (stage.value.key === 'practical') return `已评分 ${practicalFinished.value} / ${store.practical.queue.length} 队`
  return `${stage.value.questionCount} 题 · ${Math.round(stage.value.duration / 60)} 分钟`
})

const isJudging = computed(() => !!judgeTeam.value)

function pad(value) {
  return String(value).padStart(2, '0')
}

function boxOwner(index) {
  const id = Object.keys(oralRound.value.boxIndex).find((teamId) => oralRound.value.boxIndex[teamId] === index)
  return id ? store.teamById(id) : null
}

function practicalTeamState(team) {
  if (store.practical.finished[team.id]) return '已评分'
  if (store.practical.current !== team.id) return '待上场'
  if (!store.practical.startedAt && !store.practical.confirmedAt) return '已上场'
  if (store.practical.startedAt && !store.practical.confirmedAt) return '作答中'
  return '裁判评分中'
}

function practicalScore(team) {
  const avg = store.judgeAvg('practical', team.id)
  return avg == null ? null : Math.round(avg * 10) / 10
}

function practicalJudgeCount(team) {
  return store.judgeCount('practical', team.id)
}

function practicalDims(team) {
  return SCORE_DIMENSIONS.map((dim, index) => {
    const values = store.judges
      .map((judge) => store.judgeDims('practical', team.id, judge.id)?.[index])
      .filter((value) => typeof value === 'number')
    return {
      ...dim,
      value: values.length ? Math.round((values.reduce((a, b) => a + b, 0) / values.length) * 10) / 10 : null,
    }
  })
}

function oralJudgeCountFor(id) {
  return id ? store.judgeCount(stage.value.key, id) : 0
}

function oralAvgFor(id) {
  if (!id) return '—'
  const avg = store.judgeAvg(stage.value.key, id)
  return avg == null ? '—' : Math.round(avg * 10) / 10
}

const judgeBoxNo = computed(() => {
  if (!judgeTeam.value) return '—'
  const round = stage.value.key === 'case' ? store.case : store.practice
  const index = round.boxIndex[judgeTeam.value]
  return index == null ? '—' : pad(index + 1)
})

function statusOf(team) {
  return store.teamStatus(team.id)
}

function practiceQuestionOf(team) {
  return store.practiceQuestionFor(team.id)?.title || ''
}
</script>

<template>
  <div class="bs-screen">
    <header class="bs-topbar">
      <div class="bs-brand">
        <div class="bs-logo-lockup">
          <img class="bs-logo-gear" src="/logo-equipment.svg" alt="" />
          <span class="bs-logo-divider"></span>
          <img class="bs-logo-pcitc" src="/logo-pcitc.svg" alt="石化盈科 PCITC" />
        </div>
        <div class="bs-brand-text">
          <h1 class="bs-big-title">四时有序 · 成长有节</h1>
          <p>设备技能 AI 挑战赛 <span>·</span> 现场大屏</p>
        </div>
      </div>

      <div class="bs-header-right">
        <img class="bs-logo-youth" src="/logo-youth.svg" alt="镇海炼化新青年" />
        <span class="bs-live"><i></i>LIVE</span>
        <span class="bs-clock num">{{ realClock }}</span>
        <button type="button" class="bs-btn" :aria-label="isFull ? '退出全屏' : '全屏'" @click="toggleFullscreen">
          <component :is="isFull ? Minimize : Expand" />
          {{ isFull ? '退出全屏' : '全屏' }}
        </button>
      </div>
    </header>

    <main class="bs-main">
      <!-- 未开始 -->
      <section v-if="!store.event.started" class="bs-intro">
        <p class="bs-kicker">DEVICE SKILL · AI CHALLENGE</p>
        <h2>四时有序 · 成长有节</h2>
        <p class="bs-intro-sub">设备技能 AI 挑战赛 · 现场大屏</p>
        <div class="bs-intro-stats">
          <div><b class="num">8</b><span>参赛队伍</span></div>
          <div><b class="num">5</b><span>裁判席</span></div>
          <div><b class="num">7</b><span>比赛环节</span></div>
        </div>
        <p class="bs-intro-hint"><Clock3 /> 等待主控开始比赛</p>
        <div class="bs-intro-flow">
          <div v-for="(item, index) in store.stages" :key="item.key">
            <span class="num">{{ pad(index + 1) }}</span>
            <b>{{ item.short }}</b>
            <span>{{ item.name }}</span>
          </div>
        </div>
      </section>

      <!-- 结算 -->
      <section v-else-if="store.settlement && !store.settlement.applied" class="bs-settle">
        <header class="bs-settle-head">
          <p class="bs-kicker">{{ store.settlement.final ? 'FINAL RESULT' : 'ROUND RESULT' }}</p>
          <h2>{{ store.settlement.final ? '最终成绩' : `${store.settlement.stageName} · 结算` }}</h2>
          <p>{{ store.settlement.final ? '金奖 / 银奖 / 铜奖已产生' : store.settlement.stageKey === 'rush2' ? '按累计总分排序，前 2 队进入实操；本轮不淘汰' : '按累计总分排序，末位淘汰' }}</p>
        </header>
        <div class="bs-settle-list">
          <div
            v-for="row in store.settlement.rows"
            :key="row.teamId"
            class="bs-settle-row"
            :class="{ 'is-out': row.out && !store.settlement.final, 'is-gold': row.award === '金奖', 'is-silver': row.award === '银奖' }"
          >
            <span class="rank num">{{ pad(row.rank) }}</span>
            <span class="name">{{ row.name }}</span>
            <span class="score num">{{ row.total == null ? '—' : row.total }}</span>
            <span class="state">{{ row.award || (row.out ? '淘汰' : '晋级') }}</span>
          </div>
        </div>
        <footer class="bs-settle-foot">
          <span>{{ store.settlement.final ? '比赛结束' : `即将进入：${store.settlement.nextName}` }}</span>
          <b class="num">{{ store.settlementRemaining }}s</b>
        </footer>
      </section>

      <!-- 过渡画面：结算后等待主控推送 -->
      <section v-else-if="store.settlement && store.settlement.applied" class="bs-transition">
        <p class="bs-kicker">{{ transitionIsPeak ? 'FINAL · 1V1' : store.settlement.final ? 'FINAL RESULT' : 'NEXT ROUND' }}</p>
        <h2>{{ transitionIsPeak ? '巅峰对决' : store.settlement.final ? '最终成绩' : store.settlement.nextName }}</h2>
        <p class="bs-transition-sub">
          {{ transitionIsPeak ? '实践检验结束，两支队伍进入 1v1 巅峰对决，比分重置。' : store.settlement.final ? '最终成绩已生成，等待主控公布。' : `等待主控推送进入${store.settlement.nextName}` }}
        </p>
        <div v-if="transitionIsPeak && transitionTeams.length" class="bs-transition-duel">
          <div v-if="transitionTeams[0]" class="bs-transition-team">
            <span>TEAM {{ pad(transitionTeams[0].no) }}</span>
            <h3>{{ transitionTeams[0].name }}</h3>
            <b class="num">0</b>
            <small>比分重置</small>
          </div>
          <div class="bs-transition-vs">VS</div>
          <div v-if="transitionTeams[1]" class="bs-transition-team">
            <span>TEAM {{ pad(transitionTeams[1].no) }}</span>
            <h3>{{ transitionTeams[1].name }}</h3>
            <b class="num">0</b>
            <small>比分重置</small>
          </div>
        </div>
        <div v-if="store.settlement.rows?.length" class="bs-transition-ranking">
          <p>当前排名</p>
          <div v-for="row in store.settlement.rows" :key="row.teamId" class="bs-transition-rank-row" :class="{ 'is-out': row.out && !store.settlement.final }">
            <span class="rank num">{{ pad(row.rank) }}</span>
            <span class="name">{{ row.name }}</span>
            <span class="score num">{{ row.total == null ? '—' : row.total }}</span>
            <span class="state">{{ row.award || (row.out ? '淘汰' : '晋级') }}</span>
          </div>
        </div>
        <div class="bs-transition-wait"><i></i>等待主控推送下一环节</div>
      </section>

      <!-- 最终成绩 -->
      <section v-else-if="store.event.finished" class="bs-final">
        <p class="bs-kicker">FINAL RESULT</p>
        <h2>最终成绩</h2>
        <div class="bs-final-grid">
          <div v-if="gold" class="bs-gold-card">
            <span class="bs-medal"><Trophy /></span>
            <span class="bs-award-label">金奖</span>
            <strong>{{ gold.name }}</strong>
            <b class="num">{{ gold.total == null ? '—' : gold.total }}</b>
          </div>
          <div class="bs-silver-col">
            <div v-for="row in silver" :key="row.teamId" class="bs-silver-card">
              <span class="bs-award-label">银奖</span>
              <strong>{{ row.name }}</strong>
              <b class="num">{{ row.total == null ? '—' : row.total }}</b>
            </div>
            <div class="bs-bronze-row">
              <span class="bs-bronze-label">铜奖</span>
              <span v-for="row in bronze" :key="row.teamId" class="bs-bronze-chip">{{ row.name }}</span>
            </div>
          </div>
        </div>
        <div class="bs-final-ranking">
          <div v-for="row in finalRows" :key="row.teamId" class="bs-final-rank-row" :class="{ 'is-gold': row.award === '金奖', 'is-silver': row.award === '银奖' }">
            <span class="num">{{ pad(row.rank) }}</span>
            <b>{{ row.name }}</b>
            <span class="num">{{ row.total == null ? '—' : row.total }}</span>
            <span>{{ row.award || '—' }}</span>
          </div>
        </div>
      </section>

      <!-- 中场休息 -->
      <section v-else-if="stage.key === 'break'" class="bs-break">
        <div class="bs-card bs-break-left">
          <p class="bs-kicker">HALF TIME · 中场休息</p>
          <h2>中场休息</h2>
          <p>第二环节结束，稍作休息后进入实践检验。</p>
          <CountdownRing :seconds="store.stageRemaining" :total="stage.duration" :size="128" label="休息倒计时" />
          <span class="bs-chip">AI 中场分析{{ store.midgame ? '已导入' : '待导入' }}</span>
        </div>
        <div class="bs-card bs-break-right">
          <template v-if="store.midgame">
            <div class="bs-break-head">
              <p class="bs-kicker">AI 中场分析</p>
              <h3>{{ store.midgame.champion ? `预测冠军 · ${store.midgame.champion}` : store.midgame.title }}</h3>
              <p v-if="store.midgame.summary">{{ store.midgame.summary }}</p>
            </div>
            <div v-if="store.midgame.predictions?.length" class="bs-pred-table">
              <div class="bs-pred-head"><span>队伍</span><span>预测夺冠概率</span><span>薄弱点</span></div>
              <div v-for="item in store.midgame.predictions" :key="item.team" class="bs-pred-row">
                <span>{{ item.team }}</span>
                <b class="num">{{ item.probability != null ? `${item.probability}%` : '—' }}</b>
                <span>{{ item.weakness || '—' }}</span>
              </div>
            </div>
            <div v-else class="bs-mid-cards">
              <div v-for="item in store.midgame.cards" :key="item.team" class="bs-mid-card">
                <b>{{ item.team }}</b>
                <span>{{ item.comment }}</span>
              </div>
            </div>
          </template>
          <div v-else class="bs-mid-empty">
            <Sparkles />
            <p>等待主控导入 AI 中场分析</p>
            <div class="bs-mid-steps">
              <span><b>01</b>主控导出中场数据</span>
              <span><b>02</b>外部智能体离线解析</span>
              <span><b>03</b>导入结果即时上屏</span>
            </div>
            <div class="bs-break-rank">
              <p class="bs-kicker">LIVE RANKING · 半场排名</p>
              <div v-for="row in rankingRows.slice(0, 5)" :key="row.team.id" class="bs-break-rank-row">
                <span class="num">{{ pad(row.rank) }}</span>
                <b>{{ row.team.name }}</b>
                <span class="num">{{ row.total }}</span>
              </div>
            </div>
            <div class="bs-break-next">
              <p class="bs-kicker">NEXT ROUND</p>
              <b>第三轮 · 实践检验</b>
              <span>3 支队伍 · 3 个盲盒 · 5 名裁判三维评分</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 抢答 -->
      <section v-else-if="stage.kind === 'rush'" class="bs-rush">
        <div class="bs-card bs-rush-main">
          <template v-if="!store.rush.pushed">
            <div class="bs-rush-wait">
              <p class="bs-kicker">QUICK RESPONSE</p>
              <h2>等待主控推题</h2>
              <p>第 {{ store.rush.index + 1 }} 题 · 基础 {{ store.rushBaseCount }} 题<span v-if="store.rush.index >= store.rushBaseCount"> · 加赛</span></p>
              <div class="bs-rush-rules">
                <div><b class="num">{{ store.rushBaseCount }}</b><span>基础题</span></div>
                <div><b class="num">{{ store.rushMaxCount - store.rushBaseCount }}</b><span>备用题</span></div>
                <div><b class="num">+{{ store.rushActionScore.right }}</b><span>答对</span></div>
                <div><b class="num">{{ store.rushActionScore.wrong }}</b><span>答错</span></div>
              </div>
              <div class="bs-rush-dots">
                <span v-for="n in store.rushMaxCount" :key="n" :class="{ 'is-current': n === store.rush.index + 1, 'is-done': n < store.rush.index + 1, 'is-extra': n > store.rushBaseCount }">{{ n }}</span>
              </div>
              <CountdownRing :seconds="store.stageRemaining" :total="stage.duration" :size="128" label="环节倒计时" />
            </div>
          </template>
          <template v-else>
            <div class="bs-rush-tags">
              <span class="bs-pill">第 {{ store.rush.index + 1 }} 题 · 基础 {{ store.rushBaseCount }} 题</span>
              <span v-if="store.rush.index >= store.rushBaseCount" class="bs-pill bs-pill-gold">加赛题</span>
              <span class="bs-pill bs-pill-gold">答对 +{{ store.rushActionScore.right }} · 答错 {{ store.rushActionScore.wrong }}</span>
            </div>
            <h2 class="bs-question">
              {{ store.rushStreamTitle }}<span v-if="!store.rushStreamDone" class="stream-caret"></span>
            </h2>
            <div v-if="!Object.keys(store.rushVisibleOptions).length" class="bs-stream-hint">题目生成中…</div>
            <div v-else class="bs-options">
              <div
                v-for="(text, key) in store.rushVisibleOptions"
                :key="key"
                class="bs-option"
                :class="{ 'is-correct': (store.rush.revealed || store.rush.confirmed) && key === store.rushQuestion?.answer }"
              >
                <b>{{ key }}</b>
                <span>{{ text }}</span>
              </div>
            </div>
            <div v-if="store.rush.buzzed" class="bs-buzz" :class="{ 'is-ok': store.rush.result === 'correct', 'is-wrong': store.rush.result === 'wrong' }">
              <b>{{ store.teamById(store.rush.buzzed)?.name }}</b>
              <span>{{ store.rush.confirmed ? (store.rush.result === 'correct' ? `答对 +${store.rushActionScore.right}` : `答错 ${store.rushActionScore.wrong}`) : '抢答成功 · 现场口头作答' }}</span>
            </div>
            <div v-else-if="store.rush.confirmed && store.rush.result === 'none'" class="bs-rush-standby"><i></i>本题无人抢答，已跳过</div>
            <div v-else class="bs-rush-standby"><i></i>等待队伍抢答</div>
            <div v-if="store.rush.revealed" class="bs-explain">正确答案：{{ store.rushQuestion?.answer }} · {{ store.rushQuestion?.explain }}</div>
          </template>
        </div>
        <aside class="bs-card bs-rush-side">
          <p class="bs-kicker">STATUS</p>
          <h3>{{ store.rush.buzzed ? '已抢到' : store.rush.confirmed && store.rush.result === 'none' ? '无人抢答' : '等待抢答' }}</h3>
          <div class="bs-rush-team">{{ store.rush.buzzed ? store.teamById(store.rush.buzzed)?.name : '—' }}</div>
          <div class="bs-rush-pick">{{ store.rush.buzzed ? '口头作答中' : store.rush.confirmed && store.rush.result === 'none' ? '本题已跳过' : '每题仅接受第一支抢答队伍' }}</div>
          <div v-if="store.rush.confirmed && store.rush.result !== 'none'" class="bs-rush-result" :class="store.rush.result">
            {{ store.rush.result === 'correct' ? '答对' : '答错' }}
            <b class="num">{{ store.rush.result === 'correct' ? `+${store.rushActionScore.right}` : store.rushActionScore.wrong }}</b>
          </div>
          <CountdownRing :seconds="store.stageRemaining" :total="stage.duration" :size="128" label="环节倒计时" />
          <div class="bs-rush-rank">
            <p class="bs-kicker">LIVE RANKING</p>
            <div v-for="row in rankingRows.slice(0, 5)" :key="row.team.id" class="bs-rush-rank-row">
              <span class="num">{{ pad(row.rank) }}</span>
              <b>{{ row.team.name }}</b>
              <span class="num">{{ row.total }}</span>
            </div>
          </div>
        </aside>
      </section>

      <!-- 案例 / 实践：盲盒作答阶段 -->
      <section v-else-if="isOralStage && !oralRound.judging" class="bs-case">
        <div class="bs-card bs-case-boxes">
          <div class="bs-case-head">
            <p class="bs-kicker">{{ stage.key === 'case' ? 'CASE' : 'PRACTICE' }} · 盲盒抽题</p>
            <span class="bs-pill">{{ oralCurrent ? store.teamById(oralCurrent)?.name : '等待叫号' }}</span>
          </div>
          <div class="bs-box-grid" :class="{ 'is-three': oralBoxCount === 3 }">
            <div
              v-for="index in oralBoxCount"
              :key="index"
              class="bs-box"
              :class="{
                'is-opened': boxOwner(index - 1),
                'is-opening': oralRound.opening && oralRound.opening.boxIndex === index - 1 && !oralRound.opening.opened,
              }"
            >
              <span class="bs-box-no num">{{ pad(index) }}</span>
              <span class="bs-box-mark">{{ boxOwner(index - 1) ? '开' : '?' }}</span>
              <small>{{ boxOwner(index - 1)?.name || '未开启' }}</small>
            </div>
          </div>
          <p class="bs-case-rule">{{ oralBoxCount }} 个盲盒 · 选择叫号 · 抽到不可换</p>
        </div>

        <div class="bs-card bs-case-panel">
          <template v-if="oralCurrent && oralRound.draw[oralCurrent]">
            <div class="bs-case-team-line">
              <span class="bs-pill bs-pill-teal">{{ store.teamById(oralCurrent)?.name }}</span>
              <span class="bs-case-box-label">盲盒 {{ pad((oralRound.boxIndex[oralCurrent] ?? 0) + 1) }}</span>
            </div>
            <h2 class="bs-case-title">{{ oralQuestion?.title }}</h2>
            <p class="bs-case-text">{{ oralQuestion?.text }}</p>
            <div class="bs-mini-timers">
              <div class="bs-mini-timer" :class="{ 'is-active': oralRound.phase === 'thinking' }">
                <span>思考</span>
                <b class="num">{{ String(Math.floor(oralThinkLeft / 60)).padStart(2, '0') }}:{{ String(oralThinkLeft % 60).padStart(2, '0') }}</b>
                <span class="bs-timer-bar"><i :style="{ width: `${oralThinkPct}%` }"></i></span>
              </div>
              <div class="bs-mini-timer" :class="{ 'is-active': oralRound.phase === 'answering' }">
                <span>作答</span>
                <b class="num">{{ String(Math.floor(oralAnswerLeft / 60)).padStart(2, '0') }}:{{ String(oralAnswerLeft % 60).padStart(2, '0') }}</b>
                <span class="bs-timer-bar"><i :style="{ width: `${oralAnswerPct}%` }"></i></span>
              </div>
            </div>
            <div class="bs-case-status-row">
              <span class="bs-pill">{{ statusOf(store.teamById(oralCurrent)) }}</span>
            </div>
            <div v-if="oralRound.assist[oralCurrent]" class="bs-case-ai">
              <div class="bs-case-ai-head">
                <span><Sparkles />AI 辅助参考</span>
                <b>本环节 ×0.9</b>
              </div>
              <p>{{ oralQuestion?.assistHint }}</p>
            </div>
          </template>
          <div v-else class="bs-case-wait">
            <Box />
            <h3>{{ oralCurrent ? `等待 ${store.teamById(oralCurrent)?.name} 抽取盲盒` : '等待主控叫号' }}</h3>
            <p>抽题后开始 60 秒思考，再进入 300 秒作答</p>
            <div class="bs-case-wait-stats">
              <div><b class="num">{{ oralBoxCount }}</b><span>个盲盒</span></div>
              <div><b class="num">5</b><span>名裁判</span></div>
              <div><b class="num">60+300</b><span>思考+作答（秒）</span></div>
            </div>
            <p class="bs-case-wait-progress">已开启 {{ Object.keys(oralRound.draw).length }} / {{ oralBoxCount }} · 已判分 {{ oralRound.queue.filter((id) => oralRound.finished[id]).length }} / {{ oralRound.queue.length }} 队</p>
          </div>
        </div>

        <aside class="bs-card bs-case-rank">
          <div class="bs-case-head">
            <p class="bs-kicker">LIVE RANKING</p>
            <span class="bs-pill">当前排名</span>
          </div>
          <div class="bs-rank-list">
            <div v-for="row in rankingRows.slice(0, 5)" :key="row.team.id" class="bs-rank-row" :class="{ 'is-top': row.rank <= 3 }">
              <span class="bs-rank-no num">{{ pad(row.rank) }}</span>
              <span class="bs-rank-name">{{ row.team.name }}</span>
              <span class="bs-rank-bar"><i :style="{ width: `${Math.max(5, (row.total / maxTotal) * 100)}%` }"></i></span>
              <span class="bs-rank-score num">{{ row.total }}</span>
            </div>
          </div>
          <div class="bs-case-progress">
            <span>已判分 {{ oralRound.queue.filter((id) => oralRound.finished[id]).length }} / {{ oralRound.queue.length }} 队</span>
            <span>已提交 {{ Object.keys(oralRound.submitted).length }} 队</span>
          </div>
        </aside>
      </section>

      <!-- 实操组装：1v1 巅峰对决 -->
      <section v-else-if="stage.key === 'practical'" class="bs-practical">
        <div class="bs-practical-head">
          <p class="bs-kicker">FINAL · 1V1</p>
          <h2>巅峰对决</h2>
          <p>{{ practicalQuestion.title }}</p>
        </div>
        <div class="bs-pk-grid">
          <div
            v-if="practicalTeams[0]"
            class="bs-pk-card"
            :class="{ 'is-current': practicalCurrent === practicalTeams[0].id, 'is-finished': store.practical.finished[practicalTeams[0].id] }"
          >
            <span class="bs-pk-no">TEAM {{ pad(practicalTeams[0].no) }}</span>
            <h3>{{ practicalTeams[0].name }}</h3>
            <div v-if="practicalScore(practicalTeams[0]) == null" class="bs-pk-pending">待评分</div>
            <div v-else class="bs-pk-score num">{{ practicalScore(practicalTeams[0]) }}</div>
            <div class="bs-pk-state">{{ practicalTeamState(practicalTeams[0]) }}</div>
            <div class="bs-pk-judge">{{ practicalJudgeCount(practicalTeams[0]) }} / 5 裁判已提交</div>
            <div class="bs-pk-dims">
              <div v-for="dim in practicalDims(practicalTeams[0])" :key="dim.key"><span>{{ dim.label }}<small>/{{ dim.max }}</small></span><b class="num">{{ dim.value ?? '—' }}</b></div>
            </div>
          </div>
          <div class="bs-pk-vs">VS</div>
          <div
            v-if="practicalTeams[1]"
            class="bs-pk-card"
            :class="{ 'is-current': practicalCurrent === practicalTeams[1].id, 'is-finished': store.practical.finished[practicalTeams[1].id] }"
          >
            <span class="bs-pk-no">TEAM {{ pad(practicalTeams[1].no) }}</span>
            <h3>{{ practicalTeams[1].name }}</h3>
            <div v-if="practicalScore(practicalTeams[1]) == null" class="bs-pk-pending">待评分</div>
            <div v-else class="bs-pk-score num">{{ practicalScore(practicalTeams[1]) }}</div>
            <div class="bs-pk-state">{{ practicalTeamState(practicalTeams[1]) }}</div>
            <div class="bs-pk-judge">{{ practicalJudgeCount(practicalTeams[1]) }} / 5 裁判已提交</div>
            <div class="bs-pk-dims">
              <div v-for="dim in practicalDims(practicalTeams[1])" :key="dim.key"><span>{{ dim.label }}<small>/{{ dim.max }}</small></span><b class="num">{{ dim.value ?? '—' }}</b></div>
            </div>
          </div>
        </div>
        <div class="bs-pk-status">
          <template v-if="practicalCurrent">
            <span class="bs-pill bs-pill-gold">当前上场 · {{ store.teamById(practicalCurrent)?.name }}</span>
            <b v-if="practicalStarted && !practicalConfirmed" class="num">{{ practicalLeft }}s</b>
            <b v-else-if="practicalConfirmed" class="num">用时 {{ store.practical.usedSeconds }}s</b>
            <span v-else>等待选手点「进行作答」</span>
          </template>
          <span v-else>等待主控推送上场</span>
        </div>
        <div class="bs-pk-rules">
          <div><b>1V1</b><span>巅峰对决</span></div>
          <div><b>5</b><span>裁判独立评分</span></div>
          <div><b>3</b><span>评分维度</span></div>
          <div><b>{{ store.practical.timeLimit }}</b><span>秒/队</span></div>
        </div>
      </section>

      <!-- 逐队判分 -->
      <section v-else-if="isJudging" class="bs-judge-grid">
        <div class="bs-card bs-judge-main">
          <div class="bs-case-head">
            <p class="bs-kicker">{{ stage.key === 'case' ? 'CASE REVIEW' : 'PRACTICE REVIEW' }} · 逐队判分</p>
            <span class="bs-pill">5 裁判独立评分</span>
          </div>
          <div class="bs-judge-team">
            <span class="bs-judge-no num">{{ pad(store.teamById(judgeTeam)?.no) }}</span>
            <h2>{{ judgeTeamName }}</h2>
          </div>
          <h3 class="bs-judge-question">{{ judgeQuestion?.title }}</h3>
          <p v-if="judgeQuestion?.text" class="bs-judge-desc">{{ judgeQuestion.text }}</p>
          <div class="bs-judge-meta">
            <div><span>盲盒</span><b>{{ judgeBoxNo }}</b></div>
            <div><span>AI 辅助</span><b>{{ store.isAssistUsed(stage.key, judgeTeam) ? '已使用 · 9折' : '未使用' }}</b></div>
            <div><span>裁判进度</span><b>{{ judgeCount }} / 5</b></div>
          </div>
          <div class="bs-ref-grid">
            <div class="bs-ref">
              <span class="bs-ref-label">专工标准答案</span>
              <p>{{ judgeQuestion?.answer }}</p>
            </div>
            <div class="bs-ref bs-ref-ai">
              <span class="bs-ref-label"><Sparkles />AI 参考答案</span>
              <p>{{ judgeQuestion?.aiAnswer }}</p>
            </div>
            <div class="bs-ref">
              <span class="bs-ref-label">评分要点</span>
              <p>{{ judgeQuestion?.answerPoints?.join(' · ') }}</p>
            </div>
          </div>
          <div class="bs-dims">
            <div v-for="dim in SCORE_DIMENSIONS" :key="dim.key"><b>{{ dim.label }}</b><span>{{ dim.hint }}</span></div>
          </div>
        </div>
        <aside class="bs-card bs-judge-side">
          <p class="bs-kicker">JUDGES</p>
          <div class="bs-judge-ring">
            <CountdownRing :seconds="judgeCount" :total="5" :size="158" label="裁判已提交" mode="count" />
          </div>
          <div class="bs-judge-list">
            <div v-for="item in store.judges" :key="item.id" class="bs-judge-row" :class="{ 'is-done': store.judgeDims(stage.key, judgeTeam, item.id) }">
              <span>{{ item.name }}</span>
              <span>{{ store.judgeDims(stage.key, judgeTeam, item.id) ? '已提交' : '待打分' }}</span>
            </div>
          </div>
          <div v-if="judgeCount >= 5" class="bs-final-score">
            <span class="bs-final-score-label">最终得分</span>
            <b class="num">{{ judgeAvg ?? '—' }}</b>
            <div class="bs-final-dims">
              <div v-for="dim in judgeDimAverages" :key="dim.key">
                <span>{{ dim.label }}<small>/{{ dim.max }}</small></span>
                <b class="num">{{ dim.value ?? '—' }}</b>
              </div>
            </div>
            <small>5 名裁判平均分</small>
          </div>
          <div v-else class="bs-score-wait">还有 <b class="num">{{ 5 - judgeCount }}</b> 名裁判待提交</div>
        </aside>
      </section>

      <!-- 普通环节：必答 / 实践 / 实操 -->
      <section v-else class="bs-main2">
        <div class="bs-card bs-stage-panel">
          <p class="bs-kicker">CURRENT ROUND</p>
          <h2 class="bs-stage-big">{{ stageTitle }}</h2>
          <p class="bs-rule">{{ stage.rule }}</p>
          <CountdownRing :seconds="store.stageRemaining" :total="stage.duration" :size="128" label="环节倒计时" />
          <div class="bs-stage-stats">
            <div><b class="num">{{ activeTeams.length }}</b><span>在赛队伍</span></div>
            <div><b class="num">{{ stage.questionCount }}</b><span>{{ stage.key === 'practice' ? '盲盒' : '题量' }}</span></div>
          </div>
          <p class="bs-stage-submit">{{ stageSubmission }}</p>
          <div v-if="stage.key === 'must'" class="bs-stage-rules">
            <p><b>01</b>12 道客观题</p>
            <p><b>02</b>每题 5 分</p>
            <p><b>03</b>全队同时作答</p>
          </div>
        </div>

        <div class="bs-card bs-rank-panel">
          <div class="bs-case-head">
            <p class="bs-kicker">LIVE RANKING</p>
            <span class="bs-pill">{{ activeTeams.length }} 支在赛队伍</span>
          </div>
          <div class="bs-rank-list bs-rank-list-lg">
            <div v-for="row in rankingRows" :key="row.team.id" class="bs-rank-row" :class="{ 'is-top': row.rank <= 3 }">
              <span class="bs-rank-no num">{{ pad(row.rank) }}</span>
              <span class="bs-rank-avatar">{{ row.team.no }}</span>
              <span class="bs-rank-name">{{ row.team.name }}</span>
              <span class="bs-rank-bar"><i :style="{ width: `${Math.max(5, (row.total / maxTotal) * 100)}%` }"></i></span>
              <span class="bs-rank-score num">{{ row.total }}</span>
            </div>
          </div>
        </div>

        <aside class="bs-card bs-status-panel">
          <div class="bs-case-head">
            <p class="bs-kicker">TEAM STATUS</p>
            <span class="bs-pill">{{ stage.short }}</span>
          </div>
          <div class="bs-status-list">
            <div v-for="team in activeTeams" :key="team.id" class="bs-status-card">
              <span class="bs-status-avatar">{{ team.no }}</span>
              <div class="bs-status-text">
                <b>{{ team.name }}</b>
                <span>{{ statusOf(team) }}</span>
                <small v-if="stage.key === 'practice' && practiceQuestionOf(team)">{{ practiceQuestionOf(team) }}</small>
                <small v-if="stage.key === 'practical'">
                  {{ store.practical.time[team.id] ? `${store.practical.time[team.id]} 秒` : '用时待录入' }} · {{ store.practical.result[team.id] || '结果待录入' }}
                </small>
              </div>
              <span class="bs-status-dot" :class="{ 'is-done': statusOf(team).includes('已') }"></span>
            </div>
          </div>
        </aside>
      </section>
    </main>

    <footer class="bs-footer">
      <div class="bs-ribbon">
        <span v-for="(item, index) in store.stages" :key="item.key" :class="{ 'is-current': index === store.stageIndex, 'is-done': index < store.stageIndex }">
          <i></i>{{ item.short }}
        </span>
      </div>
      <span>{{ store.event.name }} · 现场大屏</span>
    </footer>
  </div>
</template>

<style scoped>
.bs-screen {
  --bs-ink: #1f3b57;
  --bs-muted: #5e6b74;
  --bs-line: #d7e2ea;
  --bs-teal: #1d7a67;
  --bs-gold: #b8862f;
  --bs-card: rgba(255, 255, 255, 0.92);
  min-height: 100vh;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 18px 32px 10px;
  background:
    radial-gradient(1100px 650px at 78% -10%, rgba(126, 190, 215, 0.28), transparent 62%),
    radial-gradient(800px 520px at 4% 108%, rgba(216, 166, 87, 0.18), transparent 60%),
    linear-gradient(160deg, #f8fbfd 0%, #eef5f9 55%, #e6f0f6 100%);
  color: var(--bs-ink);
  overflow: hidden;
}

.bs-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 4px 0 16px;
  border-bottom: 1px solid var(--bs-line);
  flex: 0 0 auto;
}

.bs-brand {
  display: flex;
  align-items: center;
  gap: 18px;
  min-width: 0;
}

.bs-logo-lockup {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 0 0 auto;
}

.bs-logo-divider {
  width: 1px;
  height: 36px;
  background: #d6e2e8;
}

.bs-logo-pcitc {
  width: auto;
  height: 52px;
  max-width: 150px;
  object-fit: contain;
  flex: 0 0 auto;
}

.bs-logo-gear {
  width: 62px;
  height: 62px;
  object-fit: contain;
  flex: 0 0 auto;
}

.bs-big-title {
  font-size: clamp(34px, 3.1vw, 48px);
  line-height: 1.15;
  letter-spacing: 0.16em;
  color: var(--bs-ink);
  font-weight: 600;
  white-space: nowrap;
}

.bs-brand-text p {
  margin-top: 3px;
  color: var(--bs-muted);
  font-size: 13px;
  letter-spacing: 0.08em;
}

.bs-brand-text p span {
  margin: 0 4px;
  color: #9fb3c0;
}

.bs-header-right {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 0 0 auto;
}

.bs-logo-youth {
  height: 46px;
  width: auto;
}

.bs-live {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--bs-teal);
  font-family: var(--font-num);
  font-size: 11px;
  letter-spacing: 0.18em;
}

.bs-live i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2bb59d;
  box-shadow: 0 0 0 4px rgba(43, 181, 157, 0.14);
}

.bs-clock {
  color: var(--bs-ink);
  font-size: 21px;
  letter-spacing: 0.04em;
}

.bs-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 34px;
  padding: 0 12px;
  border: 1px solid #c7d5df;
  border-radius: 8px;
  background: #fff;
  color: var(--bs-ink);
  font-size: 12px;
}

.bs-btn:hover {
  border-color: #1f4e79;
  color: #1f4e79;
}

.bs-btn svg {
  width: 14px;
  height: 14px;
}

.bs-main {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 18px 0 8px;
}

.bs-kicker {
  color: var(--bs-muted);
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.22em;
}

.bs-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 11px;
  border: 1px solid #c7d5df;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: #36566b;
  font-size: 11px;
  white-space: nowrap;
}

.bs-pill-gold {
  border-color: #d9b77a;
  color: var(--bs-gold);
  background: #fdf7ea;
}

.bs-pill-teal {
  border-color: #9fd3c8;
  color: var(--bs-teal);
  background: #eef8f5;
}

.bs-card {
  background: var(--bs-card);
  border: 1px solid var(--bs-line);
  border-radius: 16px;
  box-shadow: 0 12px 30px rgba(31, 78, 121, 0.08);
  min-width: 0;
  min-height: 0;
}

.bs-case-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

/* ---------- intro ---------- */
.bs-intro {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  text-align: center;
}

.bs-intro h2 {
  font-size: clamp(42px, 4.4vw, 74px);
  font-weight: 600;
  letter-spacing: 0.16em;
  color: var(--bs-ink);
}

.bs-intro-sub {
  color: var(--bs-muted);
  font-size: 15px;
}

.bs-intro-stats {
  display: flex;
  gap: 0;
  margin-top: 18px;
}

.bs-intro-stats > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 110px;
  padding: 0 24px;
  border-left: 1px solid var(--bs-line);
}

.bs-intro-stats > div:first-child {
  border-left: 0;
}

.bs-intro-stats b {
  color: var(--bs-teal);
  font-size: 36px;
  line-height: 1;
}

.bs-intro-stats span {
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-intro-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 18px;
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-intro-hint svg {
  width: 14px;
  height: 14px;
}

/* ---------- settlement ---------- */
.bs-settle {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  width: min(1200px, 100%);
  margin: 0 auto;
  min-height: 0;
}

.bs-settle-head {
  text-align: center;
  margin-bottom: 18px;
}

.bs-settle-head h2 {
  font-size: clamp(34px, 3.2vw, 44px);
  font-weight: 600;
  letter-spacing: 0.06em;
  margin-top: 4px;
}

.bs-settle-head p {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-settle-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bs-settle-row {
  display: grid;
  grid-template-columns: 64px minmax(0, 1fr) 120px 110px;
  align-items: center;
  gap: 14px;
  min-height: 58px;
  padding: 0 22px;
  border: 1px solid var(--bs-line);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.92);
}

.bs-settle-row.is-out {
  opacity: 0.66;
  background: #f4f7f9;
}

.bs-settle-row.is-gold {
  border-color: #d9b77a;
  background: linear-gradient(90deg, #fdf7ea, #fff);
}

.bs-settle-row.is-silver {
  border-color: #b9d6e3;
  background: linear-gradient(90deg, #eef7fb, #fff);
}

.bs-settle-row .rank {
  color: #8fa3af;
  font-size: 18px;
}

.bs-settle-row .name {
  font-size: clamp(18px, 1.6vw, 24px);
  font-weight: 500;
}

.bs-settle-row .score {
  text-align: right;
  font-size: clamp(22px, 1.8vw, 30px);
  color: var(--bs-ink);
}

.bs-settle-row .state {
  text-align: right;
  color: var(--bs-teal);
  font-size: 13px;
}

.bs-settle-row.is-out .state {
  color: #7b8f9d;
}

.bs-settle-row.is-gold .state {
  color: var(--bs-gold);
  font-weight: 600;
}

.bs-settle-foot {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 12px;
  margin-top: 18px;
  color: var(--bs-muted);
  font-size: 14px;
  letter-spacing: 0.08em;
}

.bs-settle-foot b {
  color: var(--bs-teal);
  font-size: 26px;
}

/* ---------- final ---------- */
.bs-final {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 0;
}

.bs-final > h2 {
  font-size: clamp(36px, 3.4vw, 52px);
  font-weight: 600;
  letter-spacing: 0.14em;
}

.bs-final-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 16px;
  width: min(1080px, 100%);
}

.bs-gold-card,
.bs-silver-card,
.bs-bronze-row {
  border: 1px solid #d9b77a;
  background: linear-gradient(180deg, #fdf7ea, #fff);
  border-radius: 16px;
}

.bs-gold-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 24px 20px;
  text-align: center;
}

.bs-medal {
  display: grid;
  place-items: center;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  background: #f5e6c6;
  color: var(--bs-gold);
}

.bs-medal svg {
  width: 28px;
  height: 28px;
}

.bs-award-label {
  color: var(--bs-gold);
  font-size: 10.5px;
  letter-spacing: 0.16em;
}

.bs-gold-card strong {
  font-size: clamp(26px, 2.4vw, 38px);
  font-weight: 600;
}

.bs-gold-card b {
  color: var(--bs-teal);
  font-size: 30px;
}

.bs-silver-col {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.bs-silver-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 16px;
  border-color: #b9d6e3;
  background: linear-gradient(180deg, #eef7fb, #fff);
}

.bs-silver-card strong {
  font-size: 19px;
}

.bs-silver-card b {
  margin-left: auto;
  color: var(--bs-ink);
  font-size: 21px;
}

.bs-bronze-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 10px 14px;
  border-color: #e3d4c4;
  background: #fbf7f2;
}

.bs-bronze-label {
  color: #a56e46;
  font-size: 10px;
  letter-spacing: 0.1em;
  margin-right: 2px;
}

.bs-bronze-chip {
  padding: 3px 9px;
  border-radius: 999px;
  background: #f4e7db;
  color: #8a5a36;
  font-size: 11px;
}

.bs-award-strip {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  justify-content: center;
  width: min(1080px, 100%);
  padding: 10px 16px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.8);
  color: var(--bs-muted);
  font-size: 11.5px;
}

.bs-award-strip b {
  color: var(--bs-ink);
  margin-left: 4px;
}

.bs-final-hint {
  color: var(--bs-muted);
  font-size: 11px;
}

/* ---------- break ---------- */
.bs-break {
  flex: 1;
  display: grid;
  grid-template-columns: 340px minmax(0, 1fr);
  gap: 16px;
  min-height: 0;
}

.bs-break-left,
.bs-break-right {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 10px;
  padding: 24px;
}

.bs-break-left {
  align-items: center;
  text-align: center;
}

.bs-break-left h2 {
  font-size: clamp(34px, 3vw, 48px);
  font-weight: 600;
  letter-spacing: 0.14em;
}

.bs-break-left p {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-chip {
  padding: 4px 10px;
  border: 1px solid #cfdde7;
  border-radius: 999px;
  background: #fff;
  color: #36566b;
  font-size: 10px;
}

.bs-break-right {
  justify-content: flex-start;
  overflow: auto;
}

.bs-break-head h3 {
  margin-top: 4px;
  font-size: 19px;
}

.bs-break-head p {
  margin-top: 4px;
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-pred-table {
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  overflow: hidden;
}

.bs-pred-head,
.bs-pred-row {
  display: grid;
  grid-template-columns: 1.1fr 0.8fr 1.6fr;
  gap: 10px;
  align-items: center;
  padding: 8px 12px;
  font-size: 12px;
}

.bs-pred-head {
  background: #f2f7fa;
  color: var(--bs-muted);
  font-size: 10px;
}

.bs-pred-row {
  border-top: 1px solid #e6edf2;
}

.bs-pred-row b {
  color: var(--bs-teal);
}

.bs-mid-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.bs-mid-card {
  padding: 9px 11px;
  border: 1px solid var(--bs-line);
  border-radius: 9px;
  background: #fbfdfe;
}

.bs-mid-card b {
  color: var(--bs-teal);
  font-size: 12px;
}

.bs-mid-card span {
  display: block;
  margin-top: 2px;
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-mid-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--bs-muted);
  font-size: 13px;
}

.bs-mid-empty svg {
  width: 32px;
  height: 32px;
  color: var(--bs-gold);
}

.bs-mid-steps {
  display: flex;
  gap: 8px;
  margin-top: 8px;
  flex-wrap: wrap;
  justify-content: center;
}

.bs-mid-steps span {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 6px 9px;
  border: 1px solid var(--bs-line);
  border-radius: 7px;
  background: #fff;
  font-size: 10px;
}

.bs-mid-steps b {
  color: var(--bs-gold);
  font-family: var(--font-num);
}

/* ---------- rush ---------- */
.bs-rush {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
  min-height: 0;
}

.bs-rush-main,
.bs-rush-side {
  padding: 22px 26px;
}

.bs-rush-main {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
}

.bs-rush-wait {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  text-align: center;
}

.bs-rush-wait h2 {
  font-size: clamp(32px, 3vw, 46px);
  font-weight: 600;
  letter-spacing: 0.08em;
}

.bs-rush-wait p {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-rush-tags {
  display: flex;
  gap: 8px;
}

.bs-question {
  font-size: clamp(28px, 2.6vw, 44px);
  line-height: 1.45;
  font-weight: 600;
  color: var(--bs-ink);
}

.bs-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.bs-option {
  display: flex;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid #cfdde7;
  border-radius: 11px;
  background: #f7fafc;
  color: #2b4354;
  font-size: clamp(15px, 1.2vw, 21px);
  line-height: 1.5;
}

.bs-option b {
  color: #1f4e79;
  font-family: var(--font-num);
  font-size: 1.05em;
  flex: 0 0 auto;
}

.bs-option.is-correct {
  border-color: #1d7a67;
  background: #e3f4ef;
  color: #145c4e;
}

.bs-buzz {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border: 1px solid #d9b77a;
  border-radius: 10px;
  background: linear-gradient(90deg, #fdf3e3, #fffaf2);
  color: #5a4318;
}

.bs-buzz b {
  font-size: 24px;
}

.bs-buzz span {
  font-size: 13px;
}

.bs-buzz.is-ok {
  border-color: #9fd3c8;
  background: #eef8f5;
  color: #145c4e;
}

.bs-buzz.is-wrong {
  border-color: #e5b3aa;
  background: #fdf0ed;
  color: #8f2d22;
}

.bs-rush-standby {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--bs-muted);
  font-size: 13px;
}

.bs-rush-standby i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #d8a657;
  animation: bsPulse 1.6s ease-in-out infinite;
}

@keyframes bsPulse {
  50% {
    box-shadow: 0 0 0 6px rgba(216, 166, 87, 0.12);
  }
}

.bs-explain {
  padding: 10px 14px;
  border: 1px solid #9fd3c8;
  border-radius: 9px;
  background: #eef8f5;
  color: #2b4354;
  font-size: 12px;
}

.bs-rush-side {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  text-align: center;
}

.bs-rush-side h3 {
  font-size: 24px;
  font-weight: 600;
}

.bs-rush-team {
  color: var(--bs-teal);
  font-size: clamp(22px, 2vw, 32px);
  font-weight: 600;
}

.bs-rush-pick {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-rush-result {
  display: flex;
  align-items: baseline;
  gap: 5px;
  margin-top: 4px;
  padding: 5px 14px;
  border-radius: 999px;
  background: #eef8f5;
  color: var(--bs-teal);
  font-size: 15px;
}

.bs-rush-result.wrong {
  background: #fdf0ed;
  color: #8f2d22;
}

.bs-rush-result b {
  font-size: 22px;
}

/* ---------- case ---------- */
.bs-case {
  flex: 1;
  display: grid;
  grid-template-columns: 1.05fr 1.1fr 0.72fr;
  gap: 14px;
  min-height: 0;
}

.bs-case-boxes,
.bs-case-panel,
.bs-case-rank {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px;
  min-height: 0;
}

.bs-box-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.bs-box {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  border: 1px solid #cfdde7;
  border-radius: 13px;
  background: linear-gradient(180deg, #f7fbfd, #eaf3f8);
  color: var(--bs-muted);
}

.bs-box-no {
  color: #8fa3af;
  font-size: 10px;
  letter-spacing: 0.12em;
}

.bs-box-mark {
  color: #1f4e79;
  font-family: var(--font-num);
  font-size: clamp(26px, 2.2vw, 40px);
  font-weight: 600;
  line-height: 1.1;
}

.bs-box small {
  color: #7b8f9d;
  font-size: 10px;
}

.bs-box.is-opened {
  border-color: #7fc9b8;
  background: #e3f4ef;
}

.bs-box.is-opened .bs-box-mark {
  color: var(--bs-teal);
}

.bs-box.is-opening {
  animation: bsBoxPulse 0.8s ease-in-out infinite alternate;
}

@keyframes bsBoxPulse {
  to {
    transform: scale(1.03);
    box-shadow: 0 10px 28px rgba(31, 78, 121, 0.16);
  }
}

.bs-case-rule {
  color: #7b8f9d;
  font-size: 10px;
  text-align: center;
}

.bs-case-panel {
  justify-content: flex-start;
}

.bs-case-team-line {
  display: flex;
  align-items: center;
  gap: 8px;
}

.bs-case-box-label {
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-case-title {
  font-size: clamp(24px, 2.2vw, 36px);
  line-height: 1.4;
  font-weight: 600;
  color: var(--bs-ink);
}

.bs-case-text {
  color: #4b6373;
  font-size: clamp(13px, 1.05vw, 17px);
  line-height: 1.8;
}

.bs-mini-timers {
  display: flex;
  gap: 10px;
  margin-top: 16px;
}

.bs-mini-timer {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 12px;
  border: 1px solid var(--bs-line);
  border-radius: 9px;
  background: #f7fafc;
}

.bs-mini-timer.is-active {
  border-color: #9fd3c8;
  background: #eef8f5;
}

.bs-mini-timer span {
  color: var(--bs-muted);
  font-size: 10px;
}

.bs-mini-timer b {
  color: var(--bs-ink);
  font-size: clamp(24px, 2.2vw, 36px);
  line-height: 1.1;
}

.bs-case-status-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.bs-ai-flag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--bs-gold);
  font-size: 10.5px;
}

.bs-ai-flag svg {
  width: 12px;
  height: 12px;
}

.bs-dims {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px solid #e6edf2;
}

.bs-dims > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px 8px;
  border-radius: 7px;
  background: #f7fafc;
}

.bs-dims b {
  color: #2b4354;
  font-size: 10px;
  font-weight: 500;
}

.bs-dims span {
  color: #7b8f9d;
  font-size: 9px;
  line-height: 1.4;
}

.bs-case-wait {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 7px;
  text-align: center;
}

.bs-case-wait svg {
  width: 34px;
  height: 34px;
  color: var(--bs-gold);
}

.bs-case-wait h3 {
  font-size: 19px;
}

.bs-case-wait p {
  color: var(--bs-muted);
  font-size: 11.5px;
}

.bs-rank-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.bs-rank-row {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) 70px 54px;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  padding: 2px 4px;
  border-radius: 8px;
}

.bs-rank-row.is-top {
  background: rgba(216, 166, 87, 0.07);
}

.bs-rank-no {
  color: #8fa3af;
  font-size: 11px;
}

.bs-rank-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--bs-ink);
  font-size: 13px;
}

.bs-rank-bar {
  height: 5px;
  border-radius: 4px;
  background: #e8eff4;
  overflow: hidden;
}

.bs-rank-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #7fc9d8, #3aa6b9);
}

.bs-rank-row.is-top .bs-rank-bar i {
  background: linear-gradient(90deg, #e3c98f, #c9a45c);
}

.bs-rank-score {
  text-align: right;
  color: var(--bs-ink);
  font-size: 15px;
}

.bs-rank-row.is-top .bs-rank-score {
  color: var(--bs-gold);
}

.bs-case-progress {
  display: flex;
  flex-direction: column;
  gap: 3px;
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px solid #e6edf2;
  color: #7b8f9d;
  font-size: 10px;
}

/* ---------- judging ---------- */
.bs-judge-grid {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 470px;
  gap: 16px;
  min-height: 0;
}

.bs-judge-main,
.bs-judge-side {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 26px 30px;
  overflow: auto;
}

.bs-judge-team {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.bs-judge-no {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: #fdf7ea;
  color: var(--bs-gold);
  font-size: 17px;
}

.bs-judge-team h2 {
  font-size: clamp(32px, 3vw, 48px);
  font-weight: 600;
  letter-spacing: 0.04em;
}

.bs-judge-question {
  font-size: clamp(26px, 2.4vw, 40px);
  line-height: 1.35;
  font-weight: 600;
  color: var(--bs-ink);
}

.bs-judge-desc {
  color: #4b6373;
  font-size: clamp(13px, 1.05vw, 17px);
  line-height: 1.75;
}

.bs-answer {
  padding: 12px 16px;
  border-left: 3px solid #1d7a67;
  border-radius: 8px;
  background: #eef8f5;
}

.bs-ref-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--bs-muted);
  font-size: 10px;
  letter-spacing: 0.08em;
}

.bs-ref-label svg {
  width: 11px;
  height: 11px;
}

.bs-answer p {
  margin-top: 4px;
  color: #2b4354;
  font-size: clamp(13px, 1.05vw, 17px);
  line-height: 1.7;
  white-space: pre-wrap;
}

.bs-judge-main .bs-ref-grid {
  flex: 1;
}

.bs-ref-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.bs-ref {
  display: flex;
  flex-direction: column;
  padding: 14px 16px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: #f7fafc;
}

.bs-ref-ai {
  border-color: #9fd3c8;
  background: #eef8f5;
}

.bs-ref p {
  margin-top: 6px;
  color: #2b4354;
  font-size: clamp(13px, 1vw, 16px);
  line-height: 1.75;
}

.bs-judge-side {
  align-items: center;
}

.bs-judge-ring {
  margin: 4px 0;
}

.bs-judge-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
  width: 100%;
}

.bs-judge-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 11px 14px;
  border: 1px solid var(--bs-line);
  border-radius: 9px;
  background: #fbfdfe;
  color: var(--bs-muted);
  font-size: 14px;
}

.bs-judge-row.is-done {
  border-color: #8fc7b9;
  background: #eef8f5;
  color: #145c4e;
}

.bs-final-score {
  width: 100%;
  margin-top: auto;
  padding: 18px 20px;
  border: 1px solid #d9b77a;
  border-radius: 14px;
  background: linear-gradient(180deg, #fdf7ea, #fff);
  text-align: center;
}

.bs-final-score-label {
  display: block;
  color: var(--bs-gold);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.18em;
}

.bs-final-score > b {
  display: block;
  margin: 2px 0 4px;
  color: var(--bs-gold);
  font-size: clamp(44px, 4vw, 64px);
  font-weight: 600;
  line-height: 1.05;
}

.bs-final-dims {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
  margin-top: 10px;
}

.bs-final-dims > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 7px 6px;
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.72);
}

.bs-final-dims span {
  color: var(--bs-muted);
  font-size: 9.5px;
  white-space: nowrap;
}

.bs-final-dims b {
  color: var(--bs-ink);
  font-size: 16px;
}

.bs-final-score small {
  display: block;
  margin-top: 8px;
  color: #9a8a78;
  font-size: 10px;
}

.bs-score-wait {
  width: 100%;
  margin-top: auto;
  padding: 14px;
  border: 1px dashed var(--bs-line);
  border-radius: 10px;
  color: var(--bs-muted);
  font-size: 12px;
  text-align: center;
}

.bs-score-wait b {
  color: var(--bs-gold);
  font-size: 20px;
}

/* ---------- normal ---------- */
.bs-main2 {
  flex: 1;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr) 340px;
  gap: 16px;
  min-height: 0;
}

.bs-stage-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 24px 18px;
  text-align: center;
}

.bs-stage-big {
  font-size: clamp(28px, 2.1vw, 34px);
  line-height: 1.3;
  font-weight: 600;
  letter-spacing: 0.03em;
  color: var(--bs-ink);
  white-space: nowrap;
}

.bs-rule {
  color: var(--bs-muted);
  font-size: 11px;
  line-height: 1.65;
}

.bs-stage-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
}

.bs-stage-stats > div {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 8px;
  border: 1px solid var(--bs-line);
  border-radius: 8px;
  background: #f7fafc;
}

.bs-stage-stats b {
  color: var(--bs-ink);
  font-size: 22px;
  line-height: 1;
}

.bs-stage-stats span {
  color: var(--bs-muted);
  font-size: 9.5px;
}

.bs-stage-submit {
  color: var(--bs-teal);
  font-size: 11px;
  font-weight: 500;
}

.bs-rank-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 18px 22px;
  min-height: 0;
}

.bs-rank-list-lg {
  flex: 1;
  justify-content: space-around;
}

.bs-rank-list-lg .bs-rank-row {
  grid-template-columns: 46px 38px minmax(0, 1fr) 100px 76px;
  gap: 12px;
  min-height: 0;
  flex: 1;
  border-bottom: 1px solid #e6edf2;
  border-radius: 0;
}

.bs-rank-list-lg .bs-rank-row:last-child {
  border-bottom: 0;
}

.bs-rank-list-lg .bs-rank-row.is-top {
  background: transparent;
}

.bs-rank-avatar {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #7fd3c8;
  color: #0f4f46;
  font-family: var(--font-num);
  font-size: 12px;
  font-weight: 600;
}

.bs-rank-list-lg .bs-rank-name {
  font-size: clamp(18px, 1.55vw, 26px);
}

.bs-rank-list-lg .bs-rank-no {
  font-size: 15px;
}

.bs-rank-list-lg .bs-rank-score {
  font-size: clamp(20px, 1.8vw, 30px);
}

.bs-rank-list-lg .bs-rank-bar {
  height: 6px;
}

.bs-status-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 18px;
  min-height: 0;
}

.bs-status-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-height: 0;
  overflow: hidden;
}

.bs-status-card {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 0;
  padding: 7px 10px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: #fff;
}

.bs-status-avatar {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  flex: 0 0 auto;
  border-radius: 8px;
  background: #eef5f9;
  color: #36566b;
  font-family: var(--font-num);
  font-size: 10px;
}

.bs-status-text {
  min-width: 0;
  flex: 1;
}

.bs-status-text b {
  display: block;
  color: var(--bs-ink);
  font-size: clamp(14px, 1.05vw, 19px);
  font-weight: 500;
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.bs-status-text span {
  display: block;
  color: var(--bs-muted);
  font-size: clamp(10.5px, 0.8vw, 13px);
}

.bs-status-text small {
  display: block;
  margin-top: 1px;
  color: #8fa3af;
  font-size: 9px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.bs-status-dot {
  width: 7px;
  height: 7px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: #c7d5df;
}

.bs-status-dot.is-done {
  background: #2bb59d;
}

/* ---------- practical 1v1 ---------- */
.bs-practical {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 18px;
  min-height: 0;
}

.bs-practical-head {
  text-align: center;
}

.bs-practical-head h2 {
  font-size: clamp(40px, 4vw, 64px);
  font-weight: 600;
  letter-spacing: 0.18em;
  color: var(--bs-ink);
}

.bs-practical-head p {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-pk-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 110px minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
  width: min(1320px, 100%);
}

.bs-pk-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 26px 24px;
  border: 1px solid var(--bs-line);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 12px 30px rgba(31, 78, 121, 0.08);
  text-align: center;
}

.bs-pk-card.is-current {
  border-color: #d9b77a;
  background: linear-gradient(180deg, #fdf7ea, #fff);
  box-shadow: 0 16px 36px rgba(184, 134, 47, 0.16);
}

.bs-pk-card.is-finished {
  background: #f4f9f7;
}

.bs-pk-no {
  color: var(--bs-muted);
  font-family: var(--font-num);
  font-size: 10px;
  letter-spacing: 0.18em;
}

.bs-pk-card h3 {
  font-size: clamp(26px, 2.5vw, 40px);
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--bs-ink);
}

.bs-pk-score {
  color: var(--bs-teal);
  font-size: clamp(48px, 5vw, 76px);
  font-weight: 600;
  line-height: 1;
}

.bs-pk-pending {
  color: #9a8a78;
  font-size: 18px;
  line-height: 1.4;
}

.bs-pk-card.is-current .bs-pk-score {
  color: var(--bs-gold);
}

.bs-pk-state {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-pk-judge {
  color: #7b8f9d;
  font-size: 10.5px;
}

.bs-pk-vs {
  display: grid;
  place-items: center;
  color: #b8862f;
  font-family: var(--font-num);
  font-size: clamp(34px, 3vw, 52px);
  font-weight: 600;
  letter-spacing: 0.06em;
}

.bs-pk-status {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 34px;
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-pk-status b {
  color: var(--bs-teal);
  font-size: 26px;
}

/* ---------- footer ---------- */
.bs-footer {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 8px;
  border-top: 1px solid var(--bs-line);
  color: #7b8f9d;
  font-size: 10px;
}

.bs-ribbon {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.bs-ribbon span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #8fa3af;
}

.bs-ribbon i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}

.bs-ribbon span.is-done {
  color: #4f9e91;
}

.bs-ribbon span.is-current {
  color: var(--bs-gold);
}

@media (max-width: 1500px) {
  .bs-screen {
    padding: 14px 22px 8px;
  }

  .bs-main2 {
    grid-template-columns: 300px minmax(0, 1fr) 310px;
  }

  .bs-case {
    grid-template-columns: 1fr 1.1fr 0.68fr;
  }

  .bs-status-card {
    padding: 6px 8px;
  }
}

@media (max-width: 1200px) {
  .bs-logo-youth {
    display: none;
  }

  .bs-main2 {
    grid-template-columns: 260px minmax(0, 1fr) 280px;
  }

  .bs-stage-big {
    font-size: 26px;
  }

  .bs-status-text b {
    font-size: 12px;
  }

  .bs-case {
    grid-template-columns: 1fr 1.1fr;
  }

  .bs-case-rank {
    display: none;
  }
}

@media (max-width: 900px) {
  .bs-screen {
    height: auto;
    min-height: 100vh;
    overflow: auto;
    padding: 12px 14px;
  }

  .bs-main2,
  .bs-case,
  .bs-rush,
  .bs-break,
  .bs-judge-grid {
    grid-template-columns: 1fr;
    height: auto;
  }

  .bs-intro-stats > div {
    min-width: 70px;
    padding: 0 12px;
  }

  .bs-big-title {
    font-size: 24px;
    letter-spacing: 0.08em;
  }

  .bs-logo-gear {
    width: 46px;
    height: 46px;
  }

  .bs-logo-lockup {
    gap: 8px;
  }

  .bs-logo-divider {
    height: 28px;
  }

  .bs-logo-pcitc {
    height: 34px;
  }

  .bs-logo-youth,
  .bs-live,
  .bs-clock {
    display: none;
  }

  .bs-status-list {
    overflow: visible;
  }

  .bs-status-card {
    min-height: 52px;
  }
}
</style>

<style scoped>
/* ===== 2026-12-03 大屏字号与信息密度强化 ===== */
.bs-kicker {
  font-size: 12px;
  letter-spacing: 0.2em;
}

.bs-pill {
  padding: 5px 13px;
  font-size: 13px;
}

.bs-clock {
  font-size: 24px;
}

.bs-brand-text p {
  font-size: 15px;
}

.bs-btn {
  min-height: 38px;
  padding: 0 14px;
  font-size: 14px;
}

.bs-footer {
  font-size: 12px;
}

.bs-ribbon {
  gap: 18px;
}

/* 普通环节 */
.bs-main2 {
  grid-template-columns: 360px minmax(0, 1fr) 340px;
}

.bs-stage-panel {
  gap: 14px;
}

.bs-stage-big {
  font-size: clamp(30px, 2.2vw, 38px);
}

.bs-rule {
  font-size: 13px;
}

.bs-stage-stats b {
  font-size: 28px;
}

.bs-stage-stats span {
  font-size: 12px;
}

.bs-stage-submit {
  font-size: 14px;
}

.bs-rank-list-lg .bs-rank-row {
  grid-template-columns: 50px 44px minmax(0, 1fr) 120px 86px;
  gap: 14px;
}

.bs-rank-avatar {
  width: 42px;
  height: 42px;
  font-size: 14px;
}

.bs-rank-list-lg .bs-rank-name {
  font-size: clamp(22px, 1.75vw, 30px);
}

.bs-rank-list-lg .bs-rank-no {
  font-size: 17px;
}

.bs-rank-list-lg .bs-rank-score {
  font-size: clamp(26px, 2vw, 36px);
}

.bs-status-text b {
  font-size: clamp(17px, 1.15vw, 22px);
}

.bs-status-text span {
  font-size: clamp(12px, 0.85vw, 15px);
}

.bs-status-text small {
  font-size: clamp(10.5px, 0.75vw, 12px);
}

.bs-status-card {
  padding: 9px 12px;
}

.bs-status-avatar {
  width: 34px;
  height: 34px;
  font-size: 12px;
}

/* 案例 / 实践 */
.bs-box-no {
  font-size: 12px;
}

.bs-box-mark {
  font-size: clamp(34px, 3vw, 56px);
}

.bs-box small {
  font-size: 13px;
}

.bs-case-rule {
  font-size: 12px;
}

.bs-case-title {
  font-size: clamp(30px, 2.6vw, 46px);
}

.bs-case-text {
  font-size: clamp(15px, 1.2vw, 20px);
  line-height: 1.8;
}

.bs-mini-timer span {
  font-size: 12px;
}

.bs-mini-timer b {
  font-size: clamp(32px, 2.8vw, 48px);
}

.bs-case-box-label {
  font-size: 13px;
}

.bs-case-wait h3 {
  font-size: 24px;
}

.bs-case-wait p {
  font-size: 14px;
}

.bs-ai-flag {
  font-size: 12px;
}

.bs-dims b {
  font-size: 11.5px;
}

.bs-dims span {
  font-size: 10.5px;
}

.bs-case-rank .bs-rank-name {
  font-size: 16px;
}

.bs-case-rank .bs-rank-score {
  font-size: 20px;
}

.bs-case-rank .bs-rank-no {
  font-size: 12px;
}

.bs-case-progress {
  font-size: 12px;
}

/* 判分页 */
.bs-judge-grid {
  grid-template-columns: minmax(0, 1fr) 500px;
}

.bs-judge-no {
  width: 56px;
  height: 56px;
  font-size: 20px;
}

.bs-judge-team h2 {
  font-size: clamp(40px, 3.4vw, 56px);
}

.bs-judge-question {
  font-size: clamp(32px, 2.8vw, 48px);
  line-height: 1.35;
}

.bs-judge-desc {
  font-size: clamp(16px, 1.15vw, 21px);
}

.bs-ref-label {
  font-size: 12px;
}

.bs-ref p {
  font-size: clamp(16px, 1.15vw, 20px);
  line-height: 1.8;
}

.bs-judge-row {
  padding: 14px 17px;
  font-size: 17px;
}

.bs-final-score {
  padding: 20px 22px;
}

.bs-final-score-label {
  font-size: 12px;
}

.bs-final-score > b {
  font-size: clamp(58px, 4.5vw, 78px);
}

.bs-final-dims span {
  font-size: 11.5px;
}

.bs-final-dims b {
  font-size: 22px;
}

.bs-final-score small {
  font-size: 12px;
}

.bs-score-wait {
  font-size: 15px;
}

/* 中场 */
.bs-break-left h2 {
  font-size: clamp(42px, 3.6vw, 60px);
}

.bs-break-left p {
  font-size: 15px;
}

.bs-chip {
  font-size: 12px;
}

.bs-break-head h3 {
  font-size: 24px;
}

.bs-break-head p {
  font-size: 14px;
}

.bs-pred-head,
.bs-pred-row {
  padding: 11px 15px;
  font-size: 15px;
}

.bs-pred-head {
  font-size: 12px;
}

.bs-mid-card b {
  font-size: 15px;
}

.bs-mid-card span {
  font-size: 13px;
}

.bs-mid-steps span {
  padding: 8px 12px;
  font-size: 12px;
}

.bs-mid-empty {
  font-size: 15px;
}

/* 抢答 */
.bs-rush-wait h2 {
  font-size: clamp(38px, 3.4vw, 54px);
}

.bs-rush-wait p {
  font-size: 15px;
}

.bs-question {
  font-size: clamp(36px, 3vw, 52px);
}

.bs-option {
  padding: 18px 20px;
  font-size: clamp(17px, 1.35vw, 24px);
}

.bs-buzz b {
  font-size: 30px;
}

.bs-buzz span {
  font-size: 16px;
}

.bs-rush-standby {
  font-size: 16px;
}

.bs-rush-side h3 {
  font-size: 30px;
}

.bs-rush-pick {
  font-size: 14px;
}

.bs-explain {
  font-size: 15px;
}

/* 实操 1v1 */
.bs-practical-head h2 {
  font-size: clamp(52px, 4.5vw, 76px);
}

.bs-practical-head p {
  font-size: 15px;
}

.bs-pk-card {
  padding: 32px 28px;
}

.bs-pk-no {
  font-size: 12px;
}

.bs-pk-card h3 {
  font-size: clamp(34px, 3vw, 48px);
}

.bs-pk-score {
  font-size: clamp(64px, 6vw, 96px);
}

.bs-pk-pending {
  font-size: 24px;
}

.bs-pk-state {
  font-size: 16px;
}

.bs-pk-judge {
  font-size: 13px;
}

.bs-pk-vs {
  font-size: clamp(44px, 3.8vw, 64px);
}

.bs-pk-status {
  font-size: 15px;
}

.bs-pk-status b {
  font-size: 34px;
}

/* 结算 / 最终 */
.bs-settle-head h2 {
  font-size: clamp(42px, 3.6vw, 58px);
}

.bs-settle-head p {
  font-size: 14px;
}

.bs-settle-row {
  min-height: 70px;
  grid-template-columns: 72px minmax(0, 1fr) 140px 120px;
}

.bs-settle-row .rank {
  font-size: 20px;
}

.bs-settle-row .name {
  font-size: clamp(24px, 1.9vw, 30px);
}

.bs-settle-row .score {
  font-size: clamp(30px, 2.4vw, 38px);
}

.bs-settle-row .state {
  font-size: 16px;
}

.bs-settle-foot {
  font-size: 18px;
}

.bs-settle-foot b {
  font-size: 32px;
}

.bs-final > h2 {
  font-size: clamp(46px, 3.8vw, 64px);
}

.bs-gold-card strong {
  font-size: clamp(34px, 2.8vw, 48px);
}

.bs-gold-card b {
  font-size: 40px;
}

.bs-silver-card strong {
  font-size: 24px;
}

.bs-silver-card b {
  font-size: 28px;
}

.bs-bronze-chip {
  font-size: 14px;
}

.bs-award-strip {
  font-size: 14px;
}

@media (max-width: 1500px) {
  .bs-main2 {
    grid-template-columns: 320px minmax(0, 1fr) 310px;
  }

  .bs-stage-big {
    font-size: 34px;
  }

  .bs-judge-grid {
    grid-template-columns: minmax(0, 1fr) 450px;
  }

  .bs-rank-list-lg .bs-rank-row {
    grid-template-columns: 44px 40px minmax(0, 1fr) 90px 70px;
  }

  .bs-rank-list-lg .bs-rank-name {
    font-size: 24px;
  }

  .bs-rank-list-lg .bs-rank-score {
    font-size: 30px;
  }
}

@media (max-width: 1200px) {
  .bs-logo-youth {
    display: none;
  }

  .bs-main2 {
    grid-template-columns: 280px minmax(0, 1fr) 280px;
  }

  .bs-stage-big {
    font-size: 30px;
  }

  .bs-status-text b {
    font-size: 16px;
  }

  .bs-judge-grid {
    grid-template-columns: minmax(0, 1fr) 400px;
  }

  .bs-judge-team h2 {
    font-size: 40px;
  }

  .bs-judge-question {
    font-size: 32px;
  }
}

@media (max-width: 900px) {
  .bs-main2,
  .bs-judge-grid {
    grid-template-columns: 1fr;
  }

  .bs-settle-row {
    grid-template-columns: 46px minmax(0, 1fr) 80px 76px;
    min-height: 56px;
  }

  .bs-settle-row .name {
    font-size: 18px;
  }

  .bs-settle-row .score {
    font-size: 22px;
  }

  .bs-settle-row .state {
    font-size: 12px;
  }
}

/* ===== 信息补充块：减少空白、放大关键数字 ===== */
.bs-rush-rules {
  display: flex;
  gap: 12px;
  margin-top: 10px;
}

.bs-rush-rules > div {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 110px;
  padding: 10px 16px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.8);
}

.bs-rush-rules b {
  color: var(--bs-gold);
  font-size: 30px;
  font-weight: 600;
  line-height: 1.1;
}

.bs-rush-rules span {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-case-panel {
  justify-content: space-between;
}

.bs-case-panel .bs-dims {
  margin-top: 8px;
}

.bs-case-live {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.bs-case-live > div {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 16px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: #f7fafc;
}

.bs-case-live span {
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-case-live b {
  color: var(--bs-ink);
  font-size: 26px;
  font-weight: 600;
  line-height: 1.1;
}

.bs-case-live b em {
  margin-left: 2px;
  color: var(--bs-muted);
  font-size: 13px;
  font-style: normal;
  font-weight: 500;
}

.bs-case-wait-stats {
  display: flex;
  gap: 12px;
  margin-top: 18px;
}

.bs-case-wait-stats > div {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 120px;
  padding: 12px 18px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.75);
}

.bs-case-wait-stats b {
  color: var(--bs-teal);
  font-size: 34px;
  font-weight: 600;
  line-height: 1.1;
}

.bs-case-wait-stats span {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-case-wait-progress {
  color: #7b8f9d !important;
  font-size: 13px !important;
}

.bs-judge-meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.bs-judge-meta > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 10px 14px;
  border: 1px solid var(--bs-line);
  border-radius: 9px;
  background: #f7fafc;
}

.bs-judge-meta span {
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-judge-meta b {
  color: var(--bs-ink);
  font-size: 22px;
  font-weight: 600;
  line-height: 1.2;
}

.bs-ref {
  justify-content: center;
}

.bs-judge-main .bs-dims {
  gap: 10px;
}

.bs-judge-main .bs-dims > div {
  padding: 10px 12px;
  border: 1px solid var(--bs-line);
  border-radius: 8px;
  background: #f7fafc;
}

.bs-judge-main .bs-dims b {
  font-size: 13px;
}

.bs-judge-main .bs-dims span {
  font-size: 11px;
}

.bs-practical {
  gap: 22px;
}

.bs-pk-card {
  min-height: 400px;
  justify-content: flex-start;
  padding-top: 34px;
}

.bs-pk-dims {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
  margin-top: 16px;
  padding-top: 13px;
  border-top: 1px solid var(--bs-line);
}

.bs-pk-dims > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 8px 6px;
  border-radius: 8px;
  background: #f7fafc;
}

.bs-pk-dims span {
  color: var(--bs-muted);
  font-size: 10.5px;
  white-space: nowrap;
}

.bs-pk-dims b {
  color: var(--bs-ink);
  font-size: 20px;
  font-weight: 600;
}


.bs-case-progress-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 8px;
}

.bs-case-progress-row > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 9px 12px;
  border: 1px solid var(--bs-line);
  border-radius: 9px;
  background: #fbfdfe;
}

.bs-case-progress-row > div.is-current {
  border-color: #d9b77a;
  background: #fdf7ea;
}

.bs-case-progress-row > div.is-done {
  background: #f4f9f7;
}

.bs-case-progress-row span {
  color: var(--bs-muted);
  font-size: 10.5px;
}

.bs-case-progress-row b {
  overflow: hidden;
  color: var(--bs-ink);
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.bs-case-progress-row em {
  color: var(--bs-muted);
  font-size: 11px;
  font-style: normal;
}


.bs-case-rank .bs-rank-name {
  font-size: 18px;
}

.bs-case-rank .bs-rank-score {
  font-size: 22px;
}

.bs-case-rank .bs-rank-no {
  font-size: 13px;
}

.bs-case-progress-row b {
  font-size: 16px;
}

.bs-case-progress-row em {
  font-size: 12px;
}

.bs-judge-meta b {
  font-size: 24px;
}

.bs-ref-label {
  font-size: 13px;
}

.bs-pk-dims span {
  font-size: 11.5px;
}

.bs-pk-dims b {
  font-size: 22px;
}

.bs-settle-row .state {
  font-size: 17px;
}


/* ===== 进一步填满版面 ===== */
.bs-intro h2 {
  font-size: clamp(54px, 5.2vw, 90px);
}

.bs-intro-sub {
  font-size: 17px;
}

.bs-intro-stats b {
  font-size: 52px;
}

.bs-intro-stats span {
  font-size: 12px;
}

.bs-intro-flow {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
  width: min(1400px, 100%);
  margin-top: 40px;
}

.bs-intro-flow > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 12px 14px;
  border: 1px solid var(--bs-line);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.72);
  text-align: left;
}

.bs-intro-flow .num {
  color: var(--bs-gold);
  font-size: 11px;
}

.bs-intro-flow b {
  color: var(--bs-ink);
  font-size: 17px;
  font-weight: 600;
}

.bs-intro-flow span:last-child {
  color: var(--bs-muted);
  font-size: 11px;
}

.bs-final-ranking {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  width: min(1080px, 100%);
}

.bs-final-rank-row {
  display: grid;
  grid-template-columns: 38px minmax(0, 1fr) 76px 56px;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 14px;
  border: 1px solid var(--bs-line);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.7);
}

.bs-final-rank-row.is-gold {
  border-color: #d9b77a;
  background: #fdf7ea;
}

.bs-final-rank-row.is-silver {
  border-color: #b9d6e3;
  background: #eef7fb;
}

.bs-final-rank-row > span:first-child {
  color: #8fa3af;
  font-size: 12px;
}

.bs-final-rank-row b {
  overflow: hidden;
  color: var(--bs-ink);
  font-size: 17px;
  font-weight: 500;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.bs-final-rank-row > span:nth-of-type(2) {
  color: var(--bs-ink);
  font-size: 19px;
  text-align: right;
}

.bs-final-rank-row > span:last-child {
  color: var(--bs-teal);
  font-size: 11px;
  text-align: right;
}

.bs-break-rank {
  width: 100%;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--bs-line);
}

.bs-break-rank-row {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) 64px;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  border-bottom: 1px solid #eef3f6;
}

.bs-break-rank-row > span:first-child {
  color: #8fa3af;
  font-size: 11px;
}

.bs-break-rank-row b {
  color: var(--bs-ink);
  font-size: 16px;
  font-weight: 500;
}

.bs-break-rank-row > span:last-child {
  color: var(--bs-teal);
  font-size: 18px;
  text-align: right;
}

.bs-rush-dots {
  display: flex;
  gap: 10px;
  margin: 4px 0;
}

.bs-rush-dots span {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--bs-line);
  border-radius: 50%;
  color: var(--bs-muted);
  font-family: var(--font-num);
  font-size: 15px;
  background: #fff;
}

.bs-rush-dots span.is-current {
  border-color: var(--bs-gold);
  background: #fdf7ea;
  color: var(--bs-gold);
}

.bs-rush-dots span.is-done {
  border-color: #9fd3c8;
  background: #eef8f5;
  color: var(--bs-teal);
}

.bs-rush-rank {
  width: 100%;
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid var(--bs-line);
  text-align: left;
}

.bs-rush-rank-row {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr) 58px;
  align-items: center;
  gap: 7px;
  min-height: 36px;
  border-bottom: 1px solid #eef3f6;
}

.bs-rush-rank-row > span:first-child {
  color: #8fa3af;
  font-size: 10.5px;
}

.bs-rush-rank-row b {
  overflow: hidden;
  color: var(--bs-ink);
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.bs-rush-rank-row > span:last-child {
  color: var(--bs-teal);
  font-size: 17px;
  text-align: right;
}

.bs-timer-bar {
  display: block;
  width: 100%;
  height: 6px;
  margin-top: 6px;
  border-radius: 4px;
  background: #e8eff4;
  overflow: hidden;
}

.bs-timer-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #7fc9d8, #3aa6b9);
}

.bs-mini-timer.is-active .bs-timer-bar i {
  background: linear-gradient(90deg, #e3c98f, #c9a45c);
}

.bs-pk-rules {
  display: flex;
  gap: 12px;
  width: min(900px, 100%);
  justify-content: center;
}

.bs-pk-rules > div {
  display: flex;
  align-items: baseline;
  gap: 6px;
  padding: 8px 18px;
  border: 1px solid var(--bs-line);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
}

.bs-pk-rules b {
  color: var(--bs-gold);
  font-family: var(--font-num);
  font-size: 22px;
  font-weight: 600;
}

.bs-pk-rules span {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-pk-card {
  min-height: clamp(400px, 52vh, 560px);
}

.bs-settle {
  display: flex;
  flex-direction: column;
}

.bs-settle-list {
  flex: 1;
  justify-content: center;
}

.bs-settle-row {
  flex: 1;
  min-height: 64px;
}


.bs-break-next {
  width: 100%;
  margin-top: 18px;
  padding: 16px 18px;
  border: 1px solid #d9b77a;
  border-radius: 10px;
  background: linear-gradient(180deg, #fdf7ea, #fff);
}

.bs-break-next b {
  display: block;
  margin: 4px 0 2px;
  color: var(--bs-ink);
  font-size: 22px;
  font-weight: 600;
}

.bs-break-next > span:last-child {
  color: var(--bs-muted);
  font-size: 13px;
}

.bs-stage-rules {
  width: 100%;
  margin-top: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--bs-line);
}

.bs-stage-rules p {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-stage-rules b {
  color: var(--bs-gold);
  font-family: var(--font-num);
  font-size: 12px;
}


.bs-rush-dots span.is-extra {
  border-style: dashed;
  border-color: #d9b77a;
  background: #fffaf0;
}

.stream-caret {
  display: inline-block;
  width: 3px;
  height: 0.9em;
  margin-left: 4px;
  vertical-align: -0.08em;
  background: var(--bs-teal);
  animation: stream-blink 1s steps(2, start) infinite;
}

.bs-stream-hint {
  padding: 18px 0;
  color: var(--bs-muted);
  font-size: 18px;
  letter-spacing: 0.08em;
}

.bs-option {
  animation: stream-option 0.55s ease both;
}

@keyframes stream-blink {
  50% { opacity: 0; }
}

@keyframes stream-option {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.bs-case-panel {
  justify-content: center;
}

.bs-case-ai {
  margin-top: 14px;
  padding: 14px 16px;
  border: 1px solid #d9b77a;
  border-radius: 10px;
  background: #fdf7ea;
}

.bs-case-ai-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.bs-case-ai-head span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--bs-gold);
  font-size: 13px;
  font-weight: 600;
}

.bs-case-ai-head svg {
  width: 15px;
  height: 15px;
}

.bs-case-ai-head b {
  color: var(--bs-gold);
  font-size: 11px;
  font-weight: 500;
}

.bs-case-ai p {
  margin-top: 7px;
  color: #4b6373;
  font-size: clamp(14px, 1.05vw, 18px);
  line-height: 1.75;
}

/* ===== 大屏禁止滚动条：判分侧栏与中场内容压在首屏内 ===== */
.bs-judge-main,
.bs-judge-side {
  overflow: hidden;
}

.bs-judge-side {
  gap: 10px;
  padding: 20px 24px;
}

.bs-judge-row {
  padding: 11px 14px;
  font-size: 15px;
}

.bs-final-score {
  padding: 15px 18px;
}

.bs-final-score > b {
  font-size: clamp(54px, 4vw, 70px);
}

.bs-final-score small {
  margin-top: 5px;
}

.bs-break-right {
  overflow: hidden;
}

/* ===== 结算后的过渡画面 ===== */
.bs-transition {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  text-align: center;
  min-height: 0;
}

.bs-transition h2 {
  font-size: clamp(48px, 4.6vw, 76px);
  font-weight: 600;
  letter-spacing: 0.12em;
  color: var(--bs-ink);
}

.bs-transition-sub {
  color: var(--bs-muted);
  font-size: 16px;
}

.bs-transition-duel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 100px minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
  width: min(1100px, 100%);
  margin-top: 18px;
}

.bs-transition-team {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 240px;
  padding: 24px;
  border: 1px solid var(--bs-line);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 12px 30px rgba(31, 78, 121, 0.08);
}

.bs-transition-team > span {
  color: var(--bs-muted);
  font-family: var(--font-num);
  font-size: 11px;
  letter-spacing: 0.18em;
}

.bs-transition-team h3 {
  color: var(--bs-ink);
  font-size: clamp(28px, 2.6vw, 40px);
  font-weight: 600;
}

.bs-transition-team b {
  color: var(--bs-gold);
  font-size: clamp(44px, 4.4vw, 64px);
  line-height: 1;
}

.bs-transition-team small {
  color: var(--bs-muted);
  font-size: 12px;
}

.bs-transition-vs {
  display: grid;
  place-items: center;
  color: var(--bs-gold);
  font-family: var(--font-num);
  font-size: clamp(36px, 3vw, 52px);
  font-weight: 600;
}

.bs-transition-ranking {
  width: min(960px, 100%);
  margin-top: 14px;
  padding: 12px 16px;
  border: 1px solid var(--bs-line);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.82);
  text-align: left;
}

.bs-transition-ranking > p {
  margin-bottom: 6px;
  color: var(--bs-muted);
  font-family: var(--font-num);
  font-size: 11px;
  letter-spacing: 0.16em;
}

.bs-transition-rank-row {
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr) 90px 72px;
  gap: 10px;
  align-items: center;
  padding: 4px 0;
  border-top: 1px solid rgba(31, 78, 121, 0.08);
  font-size: 13px;
}

.bs-transition-rank-row .rank {
  color: var(--bs-muted);
}

.bs-transition-rank-row .name {
  color: var(--bs-ink);
  font-weight: 600;
}

.bs-transition-rank-row .score {
  color: var(--bs-gold);
  text-align: right;
}

.bs-transition-rank-row .state {
  color: var(--bs-muted);
  text-align: right;
}

.bs-transition-rank-row.is-out {
  opacity: 0.55;
}

.bs-transition-rank-row.is-out .state {
  color: #c0392b;
}

.bs-transition-wait {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  padding: 8px 16px;
  border: 1px dashed #cfdde7;
  border-radius: 999px;
  color: var(--bs-muted);
  font-size: 13px;
}

.bs-transition-wait i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--bs-gold);
  animation: transition-pulse 1.2s ease-in-out infinite;
}

@keyframes transition-pulse {
  50% { opacity: 0.3; }
}
</style>
