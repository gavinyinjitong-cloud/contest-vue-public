<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  BookOpenCheck,
  Check,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  Clock3,
  Gavel,
  Info,
  LogOut,
  MessageSquareQuote,
  RefreshCw,
  Save,
  ShieldCheck,
  Sparkles,
  UserRound,
} from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'
import { useAuthStore } from '../stores/auth'
import { toast } from '../ui/toast'
import { PRACTICAL_TASK } from '../data/mock'
import { SCORE_DIMENSIONS } from '../data/mock'

const store = useCompetitionStore()
const auth = useAuthStore()
const router = useRouter()

const judgeId = computed(() => auth.user?.judgeId || store.judges[0].id)
const dims = ref([32, 28, 20])

const judge = computed(() => store.judgeById(judgeId.value) || auth.user || store.judges[0])
const stage = computed(() => store.stage)
const manualTarget = ref(null)
const currentTarget = computed(() => store.currentJudgeTeam)
const target = computed(() => manualTarget.value || currentTarget.value)
const scoredTeams = computed(() => {
  const key = stage.value.key
  const queue = key === 'case' ? store.case.queue : key === 'practice' ? store.practice.queue : key === 'practical' ? store.practical.queue : []
  return queue
    .map((id) => store.teamById(id))
    .filter((team) => team && store.judgeDims(key, team.id, judgeId.value))
})
const targetTeam = computed(() => (target.value ? store.teamById(target.value) : null))

const isScoringStage = computed(() => ['case', 'practice', 'practical'].includes(stage.value.key))

const rushQuestion = computed(() => store.rushQuestion)
const rushOptions = computed(() => Object.entries(rushQuestion.value?.options || {}))
const rushCorrectText = computed(() => {
  const q = rushQuestion.value
  if (!q) return ''
  return q.options?.[q.answer] || ''
})

const question = computed(() => {
  if (!target.value) return null
  if (stage.value.key === 'case') return store.caseQuestionFor(target.value)
  if (stage.value.key === 'practice') return store.practiceQuestionFor(target.value)
  if (stage.value.key === 'practical') return PRACTICAL_TASK
  return null
})

const teamAnswer = computed(() => {
  if (!target.value) return ''
  if (stage.value.key === 'case') return store.case.answers[target.value] || ''
  if (stage.value.key === 'practice') return store.practice.answers[target.value] || ''
  if (stage.value.key === 'practical') {
    return store.practical.confirmedAt
      ? `现场实操 · 用时 ${store.practical.usedSeconds ?? '—'} 秒`
      : '等待选手确认作答'
  }
  return ''
})

const savedDims = computed(() => {
  if (!target.value) return null
  return store.judgeDims(stage.value.key, target.value, judgeId.value)
})

const isSaved = computed(() => Array.isArray(savedDims.value))
const judgeProgress = computed(() => (target.value ? store.judgeCount(stage.value.key, target.value) : 0))
const myScore = computed(() => dims.value.reduce((sum, value) => sum + Number(value || 0), 0))

const progressLabel = computed(() => {
  if (stage.value.key === 'case') return `第 ${store.case.index + 1} / ${store.case.queue.length} 队`
  if (stage.value.key === 'practice') return `第 ${store.practice.index + 1} / ${store.practice.queue.length} 队`
  if (stage.value.key === 'practical') return `第 ${store.practical.index + 1} / ${store.practical.queue.length} 队`
  return ''
})

const waitingText = computed(() => {
  if (!store.event.started) return '比赛尚未开始'
  if (stage.value.key === 'break') return '中场休息中'
  if (stage.value.key === 'case' && !store.case.judging) {
    return store.case.current ? '该队正在作答，提交后自动进入判分' : '等待主控叫号'
  }
  if (stage.value.key === 'practice' && !store.practice.judging) return '等待 3 支队伍提交，主控进入判分'
  if (stage.value.key === 'practical' && !store.practical.current) return '等待主控切换评分队伍'
  return '等待主控推送题目'
})

function loadDims() {
  const saved = savedDims.value
  const maxes = SCORE_DIMENSIONS.map((dim) => dim.max)
  if (Array.isArray(saved)) {
    // 兼容旧版 0–100 数据：如超过新维度上限，按比例折算
    dims.value = saved.map((value, i) => {
      const n = Number(value) || 0
      return n > maxes[i] ? Math.round((n * maxes[i]) / 100) : n
    })
  } else {
    dims.value = [32, 28, 20]
  }
}

watch([() => target.value, () => judgeId.value, () => stage.value.key], loadDims, { immediate: true })
watch(() => stage.value.key, () => { manualTarget.value = null })
watch(scoredTeams, (teams) => {
  if (manualTarget.value && !teams.some((t) => t.id === manualTarget.value)) manualTarget.value = null
})

function logout() {
  auth.logout()
  toast('已退出登录', 'info')
  router.replace('/login')
}

async function submitScore() {
  if (!target.value) return
  const values = dims.value.map((v) => Number(v))
  const maxes = SCORE_DIMENSIONS.map((dim) => dim.max)
  if (values.some((v, i) => Number.isNaN(v) || v < 0 || v > maxes[i])) {
    toast('三个维度分别按 0–40、0–35、0–25 分填写', 'error')
    return
  }
  const result = await store.setJudgeScore(stage.value.key, target.value, judgeId.value, values)
  if (result === false) return
  toast(isSaved.value ? '评分已更新' : '评分已提交，等待其他裁判', 'success')
  loadDims()
}

function resetDefault() {
  dims.value = [32, 28, 20]
}
</script>

<template>
  <div class="judge-page">
    <header class="judge-top">
      <div class="judge-brand">
        <img class="judge-pcitc" src="/logo-pcitc-white.png" alt="石化盈科 PCITC" />
        <div>
          <strong>{{ store.event.slogan }}</strong>
          <span>{{ store.event.name }} · 裁判评分终端</span>
        </div>
      </div>
      <div class="judge-top-right">
        <span class="stage-chip">{{ store.event.started ? stage.name : '赛前准备' }}</span>
        <span class="judge-identity">
          <UserRound class="icon" />
          <span>
            <b>{{ judge?.name }}</b>
            <small>{{ auth.user?.username }}</small>
          </span>
        </span>
        <button type="button" class="judge-logout" @click="logout">
          <LogOut class="icon" />
          退出
        </button>
      </div>
    </header>

    <main class="judge-main">
      <div class="judge-heading">
        <div>
          <p class="kicker">JUDGE · SCORING</p>
          <h1>{{ targetTeam ? targetTeam.name : '裁判端' }}</h1>
          <p class="subtle">
            {{ stage.name }}
            <template v-if="progressLabel"> · {{ progressLabel }}</template>
            <template v-if="store.isAssistUsed(stage.key, target)"> · 该队已使用 AI 辅助（本环节 9 折）</template>
          </p>
        </div>
        <div class="judge-progress-box">
          <span class="progress-label">5 裁判进度</span>
          <div class="judge-progress">
            <span
              v-for="item in store.judges"
              :key="item.id"
              class="judge-dot"
              :class="{ 'is-done': target && store.judgeDims(stage.key, target, item.id), 'is-me': item.id === judgeId }"
              :title="item.name"
            >
              {{ item.no }}
            </span>
            <b class="num">{{ judgeProgress }}/5</b>
          </div>
        </div>
      </div>

      <section v-if="!store.event.started" class="state-panel">
        <ShieldCheck class="state-icon" />
        <h2>比赛尚未开始</h2>
        <p>请等待主控在赛事总控开始比赛。</p>
      </section>

      <section v-else-if="stage.key === 'must'" class="state-panel">
        <ClipboardCheck class="state-icon" />
        <h2>本环节无需裁判操作</h2>
        <p>12 道客观题由系统自动判分，提交即出分。</p>
      </section>

      <section v-else-if="stage.kind === 'rush'" class="state-panel rush-panel">
        <div class="rush-panel-head">
          <Gavel class="state-icon" />
          <div>
            <h2>口头抢答 · 主控判定</h2>
            <p>题目推送后，裁判端同步显示正确答案与选项，供核对选手口头作答。</p>
          </div>
        </div>
        <template v-if="store.rush.pushed && rushQuestion">
          <p class="rush-question">{{ rushQuestion.title }}</p>
          <div v-if="rushOptions.length" class="judge-rush-options">
            <div
              v-for="[key, text] in rushOptions"
              :key="key"
              class="judge-rush-option"
              :class="{ 'is-correct': key === rushQuestion.answer }"
            >
              <b>{{ key }}</b>
              <span>{{ text }}</span>
              <Check v-if="key === rushQuestion.answer" class="icon" />
            </div>
          </div>
          <div class="judge-rush-answer">
            <span>正确答案</span>
            <strong>{{ rushQuestion.answer }}</strong>
            <span v-if="rushCorrectText" class="judge-rush-answer-text">{{ rushCorrectText }}</span>
          </div>
          <p v-if="rushQuestion.explain" class="judge-rush-explain">解析：{{ rushQuestion.explain }}</p>
          <p class="subtle">
            {{ store.rush.buzzed ? `${store.teamById(store.rush.buzzed)?.name} 已抢答` : '等待队伍抢答' }}
          </p>
        </template>
        <p v-else class="subtle">等待主控推送抢答题。</p>
      </section>

      <section v-else-if="stage.key === 'break'" class="state-panel">
        <Clock3 class="state-icon" />
        <h2>中场休息</h2>
        <p>休息片刻，等待主控导入 AI 中场分析。</p>
      </section>

      <section v-else-if="!target" class="state-panel">
        <Clock3 class="state-icon" />
        <h2>{{ waitingText }}</h2>
        <p v-if="!scoredTeams.length">裁判端只显示当前正在判分的队伍。</p>
        <p v-else>本环节你已评过的队伍仍可修改，选择后提交即可，直到主控结算本环节。</p>
        <div v-if="scoredTeams.length" class="row" style="flex-wrap: wrap; justify-content: center; gap: 8px; margin-top: 8px">
          <button v-for="team in scoredTeams" :key="team.id" type="button" class="btn btn-sm" @click="manualTarget = team.id">
            修改 {{ team.name }} 的评分
          </button>
        </div>
      </section>

      <div v-else class="judge-layout" :class="{ 'is-practical': stage.key === 'practical' }">
        <div v-if="stage.key !== 'practical'" class="stack">
          <section class="panel">
            <div class="panel-head">
              <div class="row"><BookOpenCheck class="head-icon" /><h2>题目与作答</h2></div>
              <span class="tag is-info">{{ progressLabel }}</span>
            </div>
            <div class="panel-body">
              <div class="ref-block primary">
                <span class="ref-label">题目 / 任务</span>
                <h3>{{ question?.title || '—' }}</h3>
                <p>{{ question?.text || '' }}</p>
              </div>

              <div class="answer-block">
                <div class="answer-head">
                  <MessageSquareQuote class="icon" />
                  <span>该队作答</span>
                </div>
                <p v-if="teamAnswer" class="answer-text">{{ teamAnswer }}</p>
                <p v-else class="muted">尚未提交作答</p>
              </div>

              <div class="ref-grid">
                <div class="ref-block">
                  <span class="ref-label">专工标准答案</span>
                  <p>{{ question?.answer || '—' }}</p>
                </div>
                <div class="ref-block ai">
                  <span class="ref-label"><Sparkles class="tiny" />AI 参考答案</span>
                  <p>{{ question?.aiAnswer || '—' }}</p>
                </div>
                <div class="ref-block">
                  <span class="ref-label">评分要点</span>
                  <p>{{ question?.answerPoints?.join(' · ') || '—' }}</p>
                </div>
              </div>
            </div>
          </section>

          <section class="panel judge-note">
            <Info class="icon" />
            <p>三个维度分别按 40 / 35 / 25 分计，合计 100 分；5 名裁判取平均。5 人全部提交才算该队判分完成。</p>
          </section>
        </div>

        <aside class="panel score-panel">
          <div class="panel-head">
            <div class="row"><Gavel class="head-icon" /><h2>三维评分</h2></div>
            <span class="tag" :class="isSaved ? 'is-ok' : 'is-warn'">{{ isSaved ? '已提交' : '待评分' }}</span>
          </div>
          <div class="panel-body">
            <div class="score-team">
              <span class="team-avatar">{{ targetTeam?.no }}</span>
              <div>
                <strong>{{ targetTeam?.name }}</strong>
                <small>{{ judge.name }} · {{ judge.org }}</small>
              </div>
              <span class="avg num">{{ myScore }}<small>本裁判得分</small></span>
            </div>

            <label v-if="scoredTeams.length || currentTarget" class="field judge-team-select">
              <span class="field-label">评分队伍</span>
              <select v-model="manualTarget" class="select">
                <option :value="null">{{ currentTarget ? `当前：${store.teamById(currentTarget)?.name}` : '当前无评分队伍' }}</option>
                <option v-for="team in scoredTeams" :key="team.id" :value="team.id">修改已评：{{ team.name }}</option>
              </select>
            </label>

            <div class="dim-list">
              <div v-for="(dim, index) in SCORE_DIMENSIONS" :key="dim.key" class="dim">
                <div class="dim-head">
                  <div>
                    <label :for="`dim-${index}`">{{ dim.label }}</label>
                    <small>{{ dim.hint }} · {{ dim.max }} 分</small>
                  </div>
                  <input
                    :id="`dim-${index}`"
                    v-model.number="dims[index]"
                    class="dim-number num"
                    type="number"
                    min="0"
                    :max="dim.max"
                    inputmode="numeric"
                  />
                </div>
                <input v-model.number="dims[index]" class="range" type="range" min="0" :max="dim.max" step="1" :aria-label="dim.label" />
              </div>
            </div>

            <div class="score-actions">
              <button type="button" class="btn btn-primary btn-lg btn-block" @click="submitScore">
                <Save class="icon" />{{ isSaved ? '更新评分' : '确认提交评分' }}
              </button>
              <button type="button" class="btn btn-ghost btn-block btn-sm" @click="resetDefault">
                <RefreshCw class="icon" />恢复默认 80 分（32+28+20）
              </button>
            </div>

            <div class="saved-hint">
              <CheckCircle2 v-if="isSaved" class="icon ok" />
              <span v-if="isSaved">已提交，可在主控进入下一队前修改。</span>
              <span v-else>提交后仍可修改，直到主控切换下一队。</span>
            </div>
          </div>
        </aside>
      </div>
    </main>

    <footer class="judge-foot">
      <span>{{ store.event.name }} · 裁判端</span>
      <span>评分数据实时同步至总控与大屏</span>
    </footer>
  </div>
</template>

<style scoped>
.judge-page {
  min-height: 100vh;
  background:
    radial-gradient(900px 500px at 100% 0%, rgb(169 118 34 / 0.08), transparent 60%),
    radial-gradient(700px 420px at 0% 100%, rgb(15 116 114 / 0.07), transparent 60%),
    var(--bg);
}

.judge-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 66px;
  padding: 10px 26px;
  background: linear-gradient(135deg, #173f52, #102a37);
  color: #f3f9fb;
  box-shadow: 0 10px 30px rgb(10 29 39 / 0.16);
}

.judge-brand {
  display: flex;
  align-items: center;
  gap: 11px;
}

.judge-logo {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: #f7fbfc;
  overflow: hidden;
}

.judge-logo img {
  width: 32px;
  height: 32px;
  object-fit: contain;
}

.judge-brand strong {
  display: block;
  font-size: 15px;
  letter-spacing: 0.06em;
}

.judge-brand span {
  display: block;
  color: #b9cdd6;
  font-size: 11px;
}

.judge-pcitc {
  width: auto;
  height: 34px;
  max-width: 110px;
  object-fit: contain;
  flex: 0 0 auto;
}

.judge-top-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.stage-chip {
  padding: 4px 11px;
  border: 1px solid rgb(255 255 255 / 0.18);
  border-radius: 999px;
  color: #d7e6eb;
  font-size: 11.5px;
}

.judge-identity {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 4px 10px;
  border: 1px solid rgb(255 255 255 / 0.18);
  border-radius: 8px;
  background: rgb(255 255 255 / 0.06);
}

.judge-identity .icon {
  width: 15px;
  height: 15px;
  color: #9ab5c0;
}

.judge-identity b {
  display: block;
  color: #eaf4f7;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.2;
}

.judge-identity small {
  display: block;
  color: #8fa8b3;
  font-family: var(--font-num);
  font-size: 9.5px;
}

.judge-logout {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 30px;
  padding: 0 9px;
  border: 1px solid rgb(255 255 255 / 0.16);
  border-radius: 7px;
  background: rgb(255 255 255 / 0.05);
  color: #d7e6eb;
  font-size: 11px;
}

.judge-logout:hover {
  background: rgb(255 255 255 / 0.1);
}

.judge-logout .icon {
  width: 13px;
  height: 13px;
}

.judge-main {
  width: min(1280px, calc(100% - 48px));
  margin: 0 auto;
  padding: 26px 0 40px;
}

.judge-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 18px;
  flex-wrap: wrap;
}

.kicker {
  color: var(--gold);
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.22em;
}

.judge-heading h1 {
  margin-top: 2px;
  font-size: 28px;
  line-height: 1.2;
  font-weight: 600;
}

.judge-progress-box {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 5px;
}

.progress-label {
  color: var(--muted);
  font-size: 11px;
}

.judge-progress {
  display: flex;
  align-items: center;
  gap: 6px;
}

.judge-dot {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--surface);
  border: 1px solid var(--line-strong);
  color: var(--muted);
  font-family: var(--font-num);
  font-size: 10.5px;
}

.judge-dot.is-me {
  outline: 2px solid rgb(15 116 114 / 0.24);
  outline-offset: 1px;
}

.judge-dot.is-done {
  background: var(--green-soft);
  border-color: transparent;
  color: var(--green);
}

.judge-progress b {
  margin-left: 4px;
  color: var(--brand);
  font-size: 14px;
}

.state-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 420px;
  padding: 40px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  text-align: center;
  box-shadow: var(--shadow-sm);
}

.state-icon {
  width: 40px;
  height: 40px;
  color: var(--teal);
}

.state-panel h2 {
  font-size: 19px;
  font-weight: 600;
}

.state-panel p {
  max-width: 620px;
  color: var(--muted);
  font-size: 13px;
}

.rush-question {
  margin-top: 8px;
  color: var(--ink) !important;
  font-size: 16px !important;
  font-weight: 600;
  line-height: 1.6;
}

.rush-panel {
  align-items: stretch;
  text-align: left;
  padding: 28px 34px;
}

.rush-panel-head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  text-align: left;
}

.rush-panel-head h2 {
  margin: 0 0 3px;
}

.rush-panel-head p {
  max-width: none;
}

.rush-panel .rush-question {
  margin: 8px 0 10px;
}

.judge-rush-options {
  display: grid;
  gap: 7px;
  margin: 8px 0 12px;
}

.judge-rush-option {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface-soft);
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.5;
}

.judge-rush-option b {
  flex: none;
  color: var(--brand);
  font-family: var(--font-num);
}

.judge-rush-option .icon {
  flex: none;
  width: 15px;
  height: 15px;
  margin-left: auto;
  color: var(--green);
}

.judge-rush-option.is-correct {
  border-color: rgb(29 122 103 / 0.45);
  background: var(--green-soft);
  color: var(--ink);
}

.judge-rush-answer {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 9px;
  background: var(--gold-soft);
  color: var(--ink);
  font-size: 13px;
}

.judge-rush-answer strong {
  color: var(--gold);
  font-family: var(--font-num);
  font-size: 20px;
}

.judge-rush-answer-text {
  font-weight: 600;
}

.judge-rush-explain {
  margin-top: 8px;
  color: var(--muted) !important;
  font-size: 12.5px !important;
  line-height: 1.7;
}

.judge-team-select {
  margin: 0 0 10px;
}

.judge-team-select .select {
  width: 100%;
}

.judge-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(360px, 0.65fr);
  gap: 16px;
  align-items: start;
}

.judge-layout.is-practical {
  grid-template-columns: minmax(0, 620px);
  justify-content: center;
}

.judge-layout.is-practical .score-panel {
  position: static;
}

.head-icon {
  width: 17px;
  height: 17px;
  color: var(--teal);
}

.ref-block {
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface-soft);
}

.ref-block.primary {
  background: linear-gradient(135deg, #f7fbfc, var(--surface));
  border-color: var(--line-strong);
}

.ref-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.06em;
}

.ref-block h3 {
  margin: 5px 0 4px;
  font-size: 16px;
  line-height: 1.5;
}

.ref-block p {
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.7;
}

.ref-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.ref-grid .ref-block.ai {
  background: var(--teal-soft);
  border-color: rgb(15 116 114 / 0.18);
}

.tiny {
  width: 12px;
  height: 12px;
}

.answer-block {
  margin-top: 12px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-left: 3px solid var(--brand-2);
  border-radius: 10px;
  background: var(--surface);
}

.answer-head {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--brand);
  font-size: 11px;
  font-weight: 600;
}

.answer-head .icon {
  width: 14px;
  height: 14px;
}

.answer-text {
  margin-top: 5px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.75;
  white-space: pre-wrap;
}

.judge-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px 16px;
  color: var(--muted);
  font-size: 12px;
}

.judge-note .icon {
  width: 15px;
  height: 15px;
  flex: 0 0 auto;
  color: var(--gold);
  margin-top: 2px;
}

.score-panel {
  position: sticky;
  top: 18px;
}

.score-panel .panel-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.score-team {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
}

.team-avatar {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--brand);
  color: #fff;
  font-family: var(--font-num);
  font-size: 15px;
}

.score-team strong {
  display: block;
  font-size: 14px;
}

.score-team small {
  display: block;
  color: var(--muted);
  font-size: 11px;
}

.avg {
  margin-left: auto;
  color: var(--gold);
  font-size: 24px;
  font-weight: 600;
  line-height: 1;
  text-align: right;
}

.avg small {
  display: block;
  margin-top: 2px;
  color: var(--muted);
  font-size: 9px;
  font-weight: 400;
}

.dim-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dim {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.dim-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.dim-head label {
  display: block;
  font-size: 13px;
  font-weight: 600;
}

.dim-head small {
  display: block;
  margin-top: 1px;
  color: var(--muted);
  font-size: 10.5px;
  line-height: 1.45;
}

.dim-number {
  width: 66px;
  height: 40px;
  padding: 0 8px;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  background: var(--surface);
  color: var(--brand);
  font-size: 20px;
  font-weight: 600;
  text-align: center;
}

.score-actions {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding-top: 4px;
}

.saved-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 18px;
  color: var(--muted);
  font-size: 11px;
}

.saved-hint .ok {
  width: 14px;
  height: 14px;
  color: var(--green);
}

.judge-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 26px;
  border-top: 1px solid var(--line);
  color: var(--muted-2);
  font-size: 10.5px;
}

@media (max-width: 1060px) {
  .judge-layout {
    grid-template-columns: 1fr;
  }

  .score-panel {
    position: static;
  }
}

@media (max-width: 760px) {
  .judge-top {
    padding: 10px 14px;
  }

  .judge-main {
    width: calc(100% - 24px);
    padding-top: 16px;
  }

  .judge-heading h1 {
    font-size: 23px;
  }

  .ref-grid {
    grid-template-columns: 1fr;
  }

  .judge-brand span {
    display: none;
  }
}
</style>
