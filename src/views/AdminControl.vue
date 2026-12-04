<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  CheckCircle2,
  ChevronRight,
  Download,
  Eye,
  Gavel,
  Megaphone,
  MonitorUp,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  SkipForward,
  Sparkles,
  Timer,
  Trophy,
  Upload,
  Users,
  Wand2,
  X,
  XCircle,
} from '@lucide/vue'
import AppShell from '../components/AppShell.vue'
import StageTimeline from '../components/StageTimeline.vue'
import RankingTable from '../components/RankingTable.vue'
import SettlementPanel from '../components/SettlementPanel.vue'
import { useCompetitionStore } from '../stores/competition'
import { toast } from '../ui/toast'

const store = useCompetitionStore()
const router = useRouter()

const detailTeam = ref(null)
const midgameInput = ref(null)
const stage = computed(() => store.stage)
const isRush = computed(() => stage.value.kind === 'rush')
const rushQuestion = computed(() => store.rushQuestion)
const currentCaseTeam = computed(() => store.case.current)
const currentPracticeTeam = computed(() => store.practice.current)
const currentPracticalTeam = computed(() => store.practical.current)

const clock = computed(() => {
  const s = store.stageRemaining
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
})

const caseJudgeCount = computed(() => (currentCaseTeam.value ? store.judgeCount('case', currentCaseTeam.value) : 0))
const practiceJudgeCount = computed(() =>
  currentPracticeTeam.value ? store.judgeCount('practice', currentPracticeTeam.value) : 0,
)
const practicalJudgeCount = computed(() =>
  currentPracticalTeam.value ? store.judgeCount('practical', currentPracticalTeam.value) : 0,
)

function startNow() {
  store.startEvent()
  toast('比赛已开始，进入第一环节', 'success')
}

function resetTimer() {
  store.resetTimer()
  toast('本环节计时已重置', 'info')
}

function toggleTimer() {
  if (store.timerRunning) {
    store.pauseTimer()
    toast('计时已暂停', 'info')
  } else {
    store.resumeTimer()
    toast('计时已继续', 'info')
  }
}

function jumpStage(index) {
  if (index === store.stageIndex) return
  if (!store.event.started) {
    toast('请先在赛事准备页开始比赛', 'error')
    return
  }
  if (store.settlement) return
  const ok = window.confirm(`切换到「${store.stages[index].name}」会重置该环节进度，确定继续？`)
  if (!ok) return
  store.enterStage(index)
  toast(`已切换到${store.stages[index].name}`, 'success')
}

function advance() {
  if (store.stage.checkpoint && !store.settledStages.includes(stage.value.key)) {
    toast('本环节为结算点，请先完成结算', 'error')
    return
  }
  if (store.advanceStage()) toast(`已进入${store.stage.name}`, 'success')
}

function settle() {
  const result = store.settleStage()
  if (!result) {
    toast('暂不满足结算条件，请先完成本环节评分', 'error')
    return
  }
  toast('结算已生成；8 秒后进入过渡画面，等待主控推送下一环节', 'success')
}

function handleSettlementAction() {
  if (!store.settlement) return
  if (store.settlement.applied) {
    store.skipSettlement()
    toast(store.event.finished ? '最终成绩已公布' : `已推送进入${store.stage.name}`, 'success')
  } else {
    store.revealSettlement()
    toast('已进入过渡画面，请确定后推送下一环节', 'info')
  }
}

async function resetEvent() {
  const ok = window.confirm('重制比赛会清空全部分数、作答和评分，并回到赛事准备，确定继续？')
  if (!ok) return
  const result = await store.resetEvent()
  if (result === false) return
  // 强制整页重载，避免旧页面继续显示已清空的分数/评分
  window.location.assign('/admin/setup')
}

function simulateMust() {
  store.simulateMustSubmissions()
  toast('已模拟其余队伍提交必答问卷', 'success')
}

function pushRush() {
  if (store.pushRush()) toast(`已推送第 ${store.rush.index + 1} 题`, 'success')
  else toast('当前题目尚未完成判定，不能推下一题', 'error')
}

function revealRush() {
  if (store.revealRush()) toast('已公布正确答案', 'success')
}

function confirmRush(ok) {
  if (store.confirmRush(ok)) {
    toast(ok ? `答对，+${store.rushActionScore.right}` : `答错，${store.rushActionScore.wrong}`, ok ? 'success' : 'error')
  }
}

function skipRush() {
  if (store.skipRush()) toast('本题无人抢答，已跳过并记录', 'info')
  else toast('当前不能跳过本题', 'error')
}

function caseTeamState(team) {
  if (team.out) return team.award ? `已淘汰 · ${team.award}` : '已淘汰'
  if (store.case.finished[team.id]) return '已判分'
  if (store.case.current === team.id) return store.teamStatus(team.id)
  return '可选'
}

function selectCaseTeam(team) {
  if (team.out) {
    toast(`${team.name} 已淘汰，不能叫号`, 'error')
    return
  }
  if (store.case.finished[team.id]) {
    toast(`${team.name} 已完成判分`, 'error')
    return
  }
  if (store.case.current) {
    toast('请先完成当前队伍的判分', 'error')
    return
  }
  if (store.callCaseTeam(team.id)) {
    toast(`已叫号：${team.name}，等待选手抽题`, 'success')
  } else {
    toast('当前不能叫号', 'error')
  }
}

function forceSubmitCase() {
  if (store.forceSubmitCase()) toast('已结束该队作答，进入判分', 'success')
  else toast('该队尚未开始作答', 'error')
}

function simulateJudges(stageKey, teamId) {
  store.simulateJudges(stageKey, teamId)
  toast('已模拟 5 名裁判提交评分', 'success')
}

function nextCase() {
  if (store.nextCaseTeam()) {
    toast(store.case.complete ? '案例判分已完成，可以结算' : '本队已判分，请选择下一队', 'success')
  } else {
    toast('需 5 名裁判全部提交后才能完成本队判分', 'error')
  }
}

function simulateCaseRemaining() {
  if (store.stage.key !== 'case') return
  if (typeof store.simulateCaseRemaining === 'function') {
    store.simulateCaseRemaining()
    return
  }
  let guard = 0
  while (store.case.queue.some((id) => !store.case.finished[id]) && guard++ < 12) {
    if (!store.case.current) {
      const next = store.case.queue.find((id) => !store.case.finished[id])
      if (!next || !store.callCaseTeam(next)) break
    }
    const id = store.case.current
    if (!id) break
    if (!store.case.draw[id] && !store.drawCaseBox(id)) break
    if (store.case.phase === 'thinking') store.startCaseAnswering(id)
    if (!store.case.submitted[id]) store.submitCaseAnswer(id, '（现场口头作答）')
    store.simulateJudges('case', id)
    if (!store.nextCaseTeam()) break
  }
  toast('已模拟剩余队伍完成案例判分', 'success')
}

function practiceTeamState(team) {
  if (team.out) return team.award ? `已淘汰 · ${team.award}` : '已淘汰'
  if (store.practice.finished[team.id]) return '已判分'
  if (store.practice.current === team.id) return store.teamStatus(team.id)
  return '可选'
}

function selectPracticeTeam(team) {
  if (team.out) return toast(`${team.name} 已淘汰，不能叫号`, 'error')
  if (store.practice.finished[team.id]) return toast(`${team.name} 已完成判分`, 'error')
  if (store.practice.current) return toast('请先完成当前队伍的判分', 'error')
  if (store.callPracticeTeam(team.id)) toast(`已叫号：${team.name}，等待选手抽题`, 'success')
  else toast('当前不能叫号', 'error')
}

function forcePracticeSubmit() {
  const id = store.practice.current
  if (!id || store.practice.submitted[id]) return
  if (store.submitPracticeAnswer(id)) toast('已结束该队作答，进入判分', 'success')
  else toast('该队尚未抽题', 'error')
}

function nextPractice() {
  if (store.nextPracticeTeam()) {
    toast(store.practice.complete ? '实践判分已完成，可以结算' : '本队已判分，请选择下一队', 'success')
  } else {
    toast('需 5 名裁判全部提交后才能完成本队判分', 'error')
  }
}

function simulatePracticeRemaining() {
  if (store.stage.key !== 'practice') return
  if (typeof store.simulatePracticeRemaining === 'function') {
    store.simulatePracticeRemaining()
    return
  }
  let guard = 0
  while (store.practice.queue.some((id) => !store.practice.finished[id]) && guard++ < 10) {
    if (!store.practice.current) {
      const next = store.practice.queue.find((id) => !store.practice.finished[id])
      if (!next || !store.callPracticeTeam(next)) break
    }
    const id = store.practice.current
    if (!id) break
    if (!store.practice.draw[id] && !store.drawPracticeBox(id)) break
    if (store.practice.phase === 'thinking') store.startPracticeAnswering(id)
    if (!store.practice.submitted[id]) store.submitPracticeAnswer(id)
    store.simulateJudges('practice', id)
    if (!store.nextPracticeTeam()) break
  }
  toast(store.practice.complete ? '已模拟完成实践判分，可以结算' : '已模拟剩余队伍', 'success')
}

function practicalTeamState(team) {
  if (team.out) return team.award ? `已淘汰 · ${team.award}` : '已淘汰'
  if (store.practical.finished[team.id]) return '已评分'
  if (store.practical.current !== team.id) return '待上场'
  if (!store.practical.startedAt && !store.practical.confirmedAt) return '已上场'
  if (store.practical.startedAt && !store.practical.confirmedAt) return '作答中'
  return '评分中'
}

function pushPracticalTeam(team) {
  if (team.out) return toast(`${team.name} 已淘汰`, 'error')
  if (store.practical.finished[team.id]) return toast(`${team.name} 已完成评分`, 'error')
  if (store.practical.current) return toast('请先完成当前队伍评分', 'error')
  if (store.pushPracticalTeam(team.id)) toast(`已推送上场：${team.name}`, 'success')
  else toast('当前不能推送上场', 'error')
}

function simulatePracticalRemaining() {
  if (store.stage.key !== 'practical') return
  if (typeof store.simulatePracticalRemaining === 'function') {
    store.simulatePracticalRemaining()
    return
  }
  let guard = 0
  while (store.practical.queue.some((id) => !store.practical.finished[id]) && guard++ < 6) {
    if (!store.practical.current) {
      const next = store.practical.queue.find((id) => !store.practical.finished[id])
      if (!next || !store.pushPracticalTeam(next)) break
    }
    const id = store.practical.current
    if (!id) break
    if (!store.practical.startedAt) store.startPracticalAnswer(id)
    if (!store.practical.confirmedAt) store.confirmPracticalAnswer(id)
    store.simulateJudges('practical', id)
    if (!store.nextPracticalTeam()) break
  }
  toast(store.practical.complete ? '已模拟完成实操评分，可以结算' : '已模拟剩余队伍', 'success')
}

function nextPractical() {
  if (store.nextPracticalTeam()) {
    toast(store.practical.complete ? '实操评分已完成，可以结算' : '本队已评分，请推送下一队', 'success')
  } else {
    toast('需选手确认作答且 5 名裁判全部提交', 'error')
  }
}

function openDetail(teamId) {
  detailTeam.value = store.teamById(teamId)
}

function closeDetail() {
  detailTeam.value = null
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function exportMidgame() {
  downloadJson('中场数据.json', store.buildMidgameExport())
  toast('中场数据已导出，可交外部智能体解析', 'success')
}

function pickMidgame() {
  midgameInput.value?.click()
}

function importMidgameFile(event) {
  const file = event.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => {
    try {
      const data = JSON.parse(reader.result)
      if (store.importMidgame(data)) toast('中场解析已导入，大屏同步展示', 'success')
      else toast('解析文件格式不正确', 'error')
    } catch (error) {
      toast('JSON 解析失败，请检查文件', 'error')
    }
  }
  reader.readAsText(file)
  event.target.value = ''
}

function judgeDone(stageKey, teamId, judgeId) {
  return !!store.judgeDims(stageKey, teamId, judgeId)
}

const stageKeys = computed(() => ['must', 'rush1', 'case', 'practice', 'rush2', 'practical'])

function scoreFor(teamId, key) {
  return store.stageScore(key, teamId)
}
</script>

<template>
  <AppShell active="control">
    <div class="page-head">
      <div>
        <h1 class="page-title">赛事总控</h1>
        <p class="page-sub">按环节推进比赛，完成推题、叫号、评分与结算。</p>
      </div>
      <div class="row">
        <template v-if="store.event.started">
          <span class="timer-pill" :class="{ 'is-low': store.stageRemaining <= 60 }">
            <Timer class="icon" />
            {{ clock }}
          </span>
          <button type="button" class="btn btn-sm" @click="toggleTimer">
            <component :is="store.timerRunning ? Pause : Play" class="icon" />
            {{ store.timerRunning ? '暂停' : '继续' }}
          </button>
          <button type="button" class="btn btn-sm" @click="resetTimer"><RotateCcw class="icon" />重置本环节计时</button>
        </template>
        <button v-else type="button" class="btn btn-primary" @click="startNow"><Play class="icon" />开始比赛</button>
        <button type="button" class="btn btn-sm btn-ghost" @click="resetEvent"><RefreshCw class="icon" />重制比赛</button>
      </div>
    </div>

    <div class="meta-grid">
      <div class="meta-card">
        <span>当前环节</span>
        <strong>{{ stage.name }}</strong>
        <small>{{ stage.rule }}</small>
      </div>
      <div class="meta-card">
        <span>下一环节</span>
        <strong>{{ store.nextStage?.name || '比赛结束' }}</strong>
        <small>{{ store.nextStage?.hint || '等待最终成绩' }}</small>
      </div>
      <div class="meta-card">
        <span>在赛队伍</span>
        <strong class="num">{{ store.activeTeams.length }} <em>/ 8</em></strong>
        <small>5 名裁判 · {{ store.judges.length }} 人已就位</small>
      </div>
      <div class="meta-card">
        <span>环节题量</span>
        <strong class="num">{{ stage.questionCount }} <em>题</em></strong>
        <small>{{ stage.checkpoint ? '本环节为结算点' : '本环节不淘汰' }}</small>
      </div>
    </div>

    <StageTimeline class="timeline-block" @select="jumpStage" />

    <div class="control-grid">
      <section class="panel team-board">
        <div class="panel-head">
          <div class="row"><Users class="head-icon" /><h2>队伍状态</h2></div>
          <span class="subtle">点击卡片查看答卷与评分</span>
        </div>
        <div class="panel-body">
          <div class="team-grid">
            <button
              v-for="team in store.visibleTeams"
              :key="team.id"
              type="button"
              class="team-card"
              :class="{ 'is-out': team.out, 'is-current': store.case.current === team.id || store.practice.current === team.id || store.practical.current === team.id }"
              @click="openDetail(team.id)"
            >
              <div class="team-top">
                <span class="team-no num">{{ String(team.no).padStart(2, '0') }}</span>
                <span class="tag" :class="team.out ? 'is-danger' : store.teamStatus(team.id).includes('判分') ? 'is-warn' : 'is-ok'">
                  {{ store.teamStatus(team.id) }}
                </span>
              </div>
              <strong class="team-name">{{ team.name }}</strong>
              <div class="team-meta">
                <span>总分 <b class="num">{{ store.totalFor(team) }}</b></span>
                <span v-if="['case', 'practice', 'practical'].includes(stage.key)" class="judge-mini">
                  {{ store.judgeCount(stage.key, team.id) }}/5 裁判
                </span>
              </div>
              <div class="team-bar">
                <i :style="{ width: `${Math.min(100, (store.totalFor(team) / 300) * 100)}%` }"></i>
              </div>
            </button>
          </div>
          <div v-if="!store.visibleTeams.length" class="empty">
            <span class="empty-title">暂无在赛队伍</span>
            <span>比赛可能已结束</span>
          </div>
        </div>
      </section>

      <aside class="panel action-panel">
        <div class="panel-head">
          <div class="row"><Gavel class="head-icon" /><h2>当前操作</h2></div>
          <span class="tag is-info">{{ stage.short }}</span>
        </div>
        <div class="panel-body">
          <!-- 必答 -->
          <template v-if="stage.key === 'must'">
            <div class="action-title">必答问卷 · 12 题</div>
            <p class="subtle">8 支队伍同时作答，提交后系统自动判分，每题 5 分。</p>
            <div class="stat-line">
              <span>已提交</span>
              <b class="num">{{ store.mustSubmittedCount }} / {{ store.activeTeams.length }}</b>
            </div>
            <div class="progress"><i :style="{ width: `${(store.mustSubmittedCount / Math.max(1, store.activeTeams.length)) * 100}%` }"></i></div>
            <div class="action-list">
              <button type="button" class="btn btn-block" @click="simulateMust">
                <Wand2 class="icon" />模拟未提交队伍
              </button>
              <button type="button" class="btn btn-primary btn-block" :disabled="!store.canAdvance" @click="advance">
                进入抢答环节<ChevronRight class="icon" />
              </button>
            </div>
            <p v-if="!store.allMustSubmitted" class="hint-line">全部队伍提交后即可推进（演示可一键模拟）。</p>
          </template>

          <!-- 抢答 -->
          <template v-else-if="isRush">
            <div class="rush-progress">
              <span v-for="i in store.rushMaxCount" :key="i" class="rush-dot" :class="{ 'is-done': i - 1 < store.rush.index, 'is-current': i - 1 === store.rush.index, 'is-extra': i > store.rushBaseCount }">{{ i }}</span>
            </div>
            <p v-if="stage.key === 'rush1'" class="rush-overtime-hint">
              基础 {{ store.rushBaseCount }} 题推完即可结算（合并第一环节分数淘汰）；若淘汰线仍并列，可选择加赛至 {{ store.rushMaxCount }} 题。
            </p>
            <template v-if="rushQuestion">
              <div class="question-box">
                <p class="question-no">
                  第 {{ store.rush.index + 1 }} 题
                  <span class="tag is-info">{{ store.rush.index >= store.rushBaseCount ? '加赛题' : `基础 ${store.rushBaseCount} 题` }}</span>
                </p>
                <h3>{{ rushQuestion.title }}</h3>
                <ul class="option-list">
                  <li v-for="(text, key) in rushQuestion.options" :key="key" :class="{ 'is-answer': key === rushQuestion.answer && store.rush.revealed }">
                    <b>{{ key }}</b><span>{{ text }}</span>
                  </li>
                </ul>
                <p class="answer-hint"><Eye class="icon" />主控可见：正确答案 {{ rushQuestion.answer }} · {{ rushQuestion.explain }}</p>
              </div>
              <div class="buzz-banner" :class="{ 'is-ok': store.rush.result === 'correct', 'is-bad': store.rush.result === 'wrong' }">
                <span v-if="store.rush.result === 'none'">本题无人抢答</span>
                <span v-else>{{ store.rush.buzzed ? `${store.teamById(store.rush.buzzed)?.name} 抢答成功` : store.rush.pushed ? '等待队伍抢答' : '尚未推题' }}</span>
                <small>{{ store.rush.result === 'none' ? '已跳过' : store.rush.revealed ? '答案已公布' : store.rush.buzzed ? '请听取口头作答' : '—' }}</small>
              </div>
              <div class="action-list">
                <button v-if="!store.rush.pushed" type="button" class="btn btn-primary btn-block" @click="pushRush">
                  <Megaphone class="icon" />推送第 1 题
                </button>
                <button v-else-if="store.rush.buzzed && !store.rush.revealed" type="button" class="btn btn-primary btn-block" @click="revealRush">
                  <Eye class="icon" />公布正确答案
                </button>
                <button v-else-if="!store.rush.buzzed && !store.rush.confirmed" type="button" class="btn btn-block" @click="skipRush">
                  <SkipForward class="icon" />本题无人抢答 · 跳过
                </button>
                <div v-else-if="store.rush.revealed && !store.rush.confirmed" class="row">
                  <button type="button" class="btn btn-teal grow" @click="confirmRush(true)">
                    <CheckCircle2 class="icon" />答对 +{{ store.rushActionScore.right }}
                  </button>
                  <button type="button" class="btn btn-danger grow" @click="confirmRush(false)">
                    <XCircle class="icon" />答错 {{ store.rushActionScore.wrong }}
                  </button>
                </div>
                <button
                  v-else-if="store.rush.confirmed && (!store.rush.complete || (store.rushCutoffTie && store.rush.index < store.rushMaxCount - 1))"
                  type="button"
                  class="btn btn-primary btn-block"
                  @click="pushRush"
                >
                  <Megaphone class="icon" />{{ store.rush.index >= store.rushBaseCount - 1 ? '推送加赛题（可选）' : '推送下一题' }}
                </button>
                <div v-else-if="store.rush.complete" class="rush-done">
                  <CheckCircle2 class="icon" />{{ store.rush.maxed ? '10 题仍并列，请按现有排名结算' : '本轮抢答已完成，可以结算' }}
                </div>
                <button v-if="store.canSettle" type="button" class="btn btn-gold btn-block" @click="settle">
                  <Trophy class="icon" />结算本轮 · 末位 {{ stage.eliminate }} 队淘汰
                </button>
                <button v-if="stage.key === 'rush2' && store.rush.complete" type="button" class="btn btn-primary btn-block" @click="advance">
                  进入实操组装<ArrowRight class="icon" />
                </button>
              </div>
            </template>
            <div v-else class="empty"><span class="empty-title">本轮抢答题已全部推完</span></div>
          </template>

          <!-- 案例研判 -->
          <template v-else-if="stage.key === 'case'">
            <div class="action-title">选择叫号 · 8 个盲盒</div>
            <p class="subtle">点击在赛队伍直接叫号，不按编号顺序；淘汰队伍已置灰。叫号后由该队在选手端抽题，思考 60s、作答 300s，提交后进入 5 裁判评分。</p>
            <div class="call-grid" :class="{ 'is-locked': !!store.case.current }">
              <button
                v-for="team in store.teams"
                :key="team.id"
                type="button"
                class="call-team"
                :class="{
                  'is-out': team.out,
                  'is-finished': store.case.finished[team.id],
                  'is-current': store.case.current === team.id,
                }"
                :disabled="team.out || store.case.finished[team.id] || !!store.case.current"
                @click="selectCaseTeam(team)"
              >
                <span class="call-no num">{{ String(team.no).padStart(2, '0') }}</span>
                <span class="call-name">{{ team.name }}</span>
                <span class="call-state">{{ caseTeamState(team) }}</span>
              </button>
            </div>
            <p v-if="store.case.current" class="hint-line">当前已叫号；完成本队判分后可重新选择下一队。</p>
            <p v-else class="hint-line">可选 {{ store.activeTeams.length }} 支在赛队伍；淘汰队伍不能叫号。</p>
            <button type="button" class="btn btn-block btn-demo" @click="simulateCaseRemaining">
              <Wand2 class="icon" />一键模拟剩余队伍完成（演示）
            </button>

            <div v-if="!store.case.current" class="action-list">
              <div v-if="store.case.complete" class="rush-done">
                <CheckCircle2 class="icon" />{{ store.case.queue.length }} 支队伍已完成案例判分
              </div>
              <button v-if="store.canSettle" type="button" class="btn btn-gold btn-block" @click="settle">
                <Trophy class="icon" />结算本轮 · 末位 2 队淘汰
              </button>
            </div>

            <template v-else>
              <div class="current-box">
                <div class="row-between">
                  <strong>{{ store.teamById(store.case.current)?.name }}</strong>
                  <span class="tag is-warn">{{ store.teamStatus(store.case.current) }}</span>
                </div>
                <p class="subtle">
                  盲盒：{{ store.caseQuestionFor(store.case.current)?.title || '等待抽取' }}
                  <template v-if="store.case.phase === 'thinking'">· 思考剩余 {{ store.caseThinkLeft }}s</template>
                  <template v-if="store.case.phase === 'answering'">· 作答剩余 {{ store.caseAnswerLeft }}s</template>
                </p>
                <div class="judge-row">
                  <span v-for="judge in store.judges" :key="judge.id" class="judge-chip" :class="{ 'is-done': judgeDone('case', store.case.current, judge.id) }">
                    {{ judge.no }}
                  </span>
                  <b class="num">{{ caseJudgeCount }}/5</b>
                </div>
              </div>
              <div class="action-list">
                <button v-if="!store.case.submitted[store.case.current]" type="button" class="btn btn-block" @click="forceSubmitCase">
                  <SkipForward class="icon" />结束该队作答并进入判分
                </button>
                <button type="button" class="btn btn-block" :disabled="!store.case.submitted[store.case.current] || caseJudgeCount >= 5" @click="simulateJudges('case', store.case.current)">
                  <Wand2 class="icon" />模拟 5 裁判打分
                </button>
                <button type="button" class="btn btn-primary btn-block" :disabled="caseJudgeCount < 5" @click="nextCase">
                  {{ store.case.queue.filter((id) => !store.case.finished[id]).length <= 1 ? '完成案例判分' : '完成本队判分' }}<ChevronRight class="icon" />
                </button>
              </div>
            </template>
          </template>

          <!-- 中场休息 -->
          <template v-else-if="stage.key === 'break'">
            <div class="action-title">中场互动</div>
            <p class="subtle">导出答题数据 → 外部智能体解析 → 导入结果，大屏即时展示。</p>
            <div class="action-list">
              <button type="button" class="btn btn-block" @click="exportMidgame"><Download class="icon" />导出中场数据</button>
              <button type="button" class="btn btn-block" @click="pickMidgame"><Upload class="icon" />导入解析结果</button>
              <input ref="midgameInput" type="file" accept=".json,application/json" hidden @change="importMidgameFile" />
              <div v-if="store.midgame" class="midgame-box">
                <strong>{{ store.midgame.title }}</strong>
                <p>{{ store.midgame.summary || '已导入解析结果' }}</p>
                <span class="tag is-ok">已上屏</span>
              </div>
              <button type="button" class="btn btn-primary btn-block" @click="advance">进入实践检验<ArrowRight class="icon" /></button>
            </div>
          </template>

          <!-- 实践检验：与案例同款，3 个盲盒 -->
          <template v-else-if="stage.key === 'practice'">
            <div class="action-title">选择叫号 · 3 个盲盒</div>
            <p class="subtle">点击在赛队伍直接叫号，不按编号顺序；淘汰队伍已置灰。叫号后由该队在选手端抽题，思考 60s、作答 300s，确认后进入 5 裁判评分。</p>
            <div class="call-grid" :class="{ 'is-locked': !!store.practice.current }">
              <button
                v-for="team in store.teams"
                :key="team.id"
                type="button"
                class="call-team"
                :class="{
                  'is-out': team.out,
                  'is-finished': store.practice.finished[team.id],
                  'is-current': store.practice.current === team.id,
                }"
                :disabled="team.out || store.practice.finished[team.id] || !!store.practice.current"
                @click="selectPracticeTeam(team)"
              >
                <span class="call-no num">{{ String(team.no).padStart(2, '0') }}</span>
                <span class="call-name">{{ team.name }}</span>
                <span class="call-state">{{ practiceTeamState(team) }}</span>
              </button>
            </div>
            <p v-if="store.practice.current" class="hint-line">当前已叫号；完成本队判分后可重新选择下一队。</p>
            <p v-else class="hint-line">可选 {{ store.activeTeams.length }} 支在赛队伍；3 个盲盒，抽完不可更换。</p>
            <button type="button" class="btn btn-block btn-demo" @click="simulatePracticeRemaining">
              <Wand2 class="icon" />一键模拟剩余队伍完成（演示）
            </button>

            <div v-if="!store.practice.current" class="action-list">
              <div v-if="store.practice.complete" class="rush-done">
                <CheckCircle2 class="icon" />{{ store.practice.queue.length }} 支队伍已完成实践判分
              </div>
              <button v-if="store.canSettle" type="button" class="btn btn-gold btn-block" @click="settle">
                <Trophy class="icon" />结算本轮 · 第 3 名银奖
              </button>
            </div>

            <template v-else>
              <div class="current-box">
                <div class="row-between">
                  <strong>{{ store.teamById(store.practice.current)?.name }}</strong>
                  <span class="tag is-warn">{{ store.teamStatus(store.practice.current) }}</span>
                </div>
                <p class="subtle">
                  盲盒：{{ store.practiceQuestionFor(store.practice.current)?.title || '等待抽取' }}
                  <template v-if="store.practice.phase === 'thinking'">· 思考剩余 {{ store.practiceThinkLeft }}s</template>
                  <template v-if="store.practice.phase === 'answering'">· 作答剩余 {{ store.practiceAnswerLeft }}s</template>
                </p>
                <div class="judge-row">
                  <span v-for="judge in store.judges" :key="judge.id" class="judge-chip" :class="{ 'is-done': judgeDone('practice', store.practice.current, judge.id) }">{{ judge.no }}</span>
                  <b class="num">{{ practiceJudgeCount }}/5</b>
                </div>
              </div>
              <div class="action-list">
                <button v-if="!store.practice.submitted[store.practice.current]" type="button" class="btn btn-block" @click="forcePracticeSubmit">
                  <SkipForward class="icon" />结束该队作答并进入判分
                </button>
                <button type="button" class="btn btn-block" :disabled="!store.practice.submitted[store.practice.current] || practiceJudgeCount >= 5" @click="simulateJudges('practice', store.practice.current)">
                  <Wand2 class="icon" />模拟 5 裁判打分
                </button>
                <button type="button" class="btn btn-primary btn-block" :disabled="practiceJudgeCount < 5" @click="nextPractice">
                  {{ store.practice.queue.filter((id) => !store.practice.finished[id]).length <= 1 ? '完成实践判分' : '完成本队判分' }}<ChevronRight class="icon" />
                </button>
              </div>
            </template>
          </template>

          <!-- 实操组装：1v1 推送上场 -->
          <template v-else-if="stage.key === 'practical'">
            <div class="action-title">1v1 巅峰对决 · 推送上场</div>
            <p class="subtle">主控选择上场队伍；选手点「进行作答」后大屏开始计时，选手确认后裁判只做打分，大屏同步出分。</p>
            <div class="call-grid">
              <button
                v-for="team in store.activeTeams"
                :key="team.id"
                type="button"
                class="call-team"
                :class="{
                  'is-finished': store.practical.finished[team.id],
                  'is-current': store.practical.current === team.id,
                }"
                :disabled="store.practical.finished[team.id] || !!store.practical.current"
                @click="pushPracticalTeam(team)"
              >
                <span class="call-no num">{{ String(team.no).padStart(2, '0') }}</span>
                <span class="call-name">{{ team.name }}</span>
                <span class="call-state">{{ practicalTeamState(team) }}</span>
              </button>
            </div>
            <p v-if="store.practical.current" class="hint-line">当前上场：{{ store.teamById(store.practical.current)?.name }}；完成本队评分后可推送另一队。</p>
            <p v-else class="hint-line">{{ store.practical.complete ? '两队均已完成评分，可以结算' : '请选择一支队伍上场比赛。' }}</p>

            <div v-if="store.practical.current" class="current-box">
              <div class="row-between">
                <strong>{{ store.teamById(store.practical.current)?.name }}</strong>
                <span class="tag is-warn">{{ practicalTeamState(store.teamById(store.practical.current)) }}</span>
              </div>
              <p class="subtle">
                <template v-if="!store.practical.startedAt && !store.practical.confirmedAt">等待选手点「进行作答」</template>
                <template v-else-if="store.practical.startedAt && !store.practical.confirmedAt">作答中 · 剩余 {{ store.practicalLeft }}s</template>
                <template v-else>已确认作答 · 用时 {{ store.practical.usedSeconds }}s</template>
              </p>
              <div class="judge-row">
                <span v-for="judge in store.judges" :key="judge.id" class="judge-chip" :class="{ 'is-done': judgeDone('practical', store.practical.current, judge.id) }">{{ judge.no }}</span>
                <b class="num">{{ practicalJudgeCount }}/5</b>
              </div>
            </div>

            <div class="action-list">
              <button v-if="!store.practical.complete" type="button" class="btn btn-block btn-demo" @click="simulatePracticalRemaining">
                <Wand2 class="icon" />一键模拟剩余队伍完成（演示）
              </button>
              <div v-if="store.practical.complete" class="rush-done">
                <CheckCircle2 class="icon" />{{ store.practical.queue.length }} 支队伍已完成实操评分
              </div>
              <template v-else>
                <button type="button" class="btn btn-block" :disabled="!store.practical.confirmedAt || practicalJudgeCount >= 5" @click="simulateJudges('practical', store.practical.current)">
                  <Wand2 class="icon" />模拟 5 裁判打分
                </button>
                <button type="button" class="btn btn-primary btn-block" :disabled="!store.practical.confirmedAt || practicalJudgeCount < 5" @click="nextPractical">
                  {{ store.practical.queue.filter((id) => !store.practical.finished[id]).length <= 1 ? '完成实操评分' : '完成本队评分' }}<ChevronRight class="icon" />
                </button>
              </template>
              <button v-if="store.canSettle" type="button" class="btn btn-gold btn-block" @click="settle">
                <Trophy class="icon" />决赛结算 · 决出金银
              </button>
            </div>
          </template>

        </div>
      </aside>
    </div>

    <RankingTable :limit="8" title="实时排名" show-link class="ranking-block" />

    <div v-if="store.midgame && stage.key !== 'break'" class="midgame-strip">
      <Sparkles class="icon" />
      <span>{{ store.midgame.title }}</span>
      <span class="tag is-ok">大屏已展示</span>
    </div>

    <!-- 结算遮罩 -->
    <div v-if="store.settlement" class="modal-backdrop settle-backdrop">
      <div class="settle-modal">
        <SettlementPanel :settlement="store.settlement" :remaining="store.settlementRemaining" :applied="!!store.settlement.applied" can-skip @skip="handleSettlementAction" />
      </div>
    </div>

    <!-- 队伍详情 -->
    <div v-if="detailTeam" class="modal-backdrop" @click.self="closeDetail">
      <div class="modal">
        <div class="modal-head">
          <div>
            <h2 class="modal-title">{{ detailTeam.name }}</h2>
            <p class="subtle">{{ stage.name }} · 累计 {{ store.totalFor(detailTeam) }} 分</p>
          </div>
          <button type="button" class="btn btn-icon btn-ghost" aria-label="关闭" @click="closeDetail"><X class="icon" /></button>
        </div>
        <div class="modal-body">
          <div class="detail-grid">
            <div class="detail-block">
              <h3>环节成绩</h3>
              <table class="table">
                <thead><tr><th>环节</th><th class="right">得分</th><th>状态</th></tr></thead>
                <tbody>
                  <tr v-for="key in stageKeys" :key="key">
                    <td>{{ store.stages.find((s) => s.key === key)?.name }}</td>
                    <td class="right num">{{ scoreFor(detailTeam.id, key) || '—' }}</td>
                    <td><span class="tag" :class="scoreFor(detailTeam.id, key) ? 'is-ok' : ''">{{ scoreFor(detailTeam.id, key) ? '已计分' : '未计分' }}</span></td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="detail-block">
              <h3>本环节信息</h3>
              <template v-if="stage.key === 'must'">
                <p class="subtle">客观题得分</p>
                <p class="big-score num">{{ store.stageScore('must', detailTeam.id) }} <small>/ 60</small></p>
                <p class="subtle">答对 {{ store.mustCorrectCount(detailTeam.id) }} / 12 题</p>
              </template>
              <template v-else-if="stage.key === 'case'">
                <p class="subtle">盲盒</p>
                <p>{{ store.caseQuestionFor(detailTeam.id)?.title || '未抽取' }}</p>
                <p class="subtle">作答</p>
                <p>{{ store.case.answers[detailTeam.id] || '未提交' }}</p>
              </template>
              <template v-else-if="stage.key === 'practice'">
                <p class="subtle">题目</p>
                <p>{{ store.practiceQuestionFor(detailTeam.id)?.title || '未抽取' }}</p>
                <p class="subtle">作答</p>
                <p>{{ store.practice.answers[detailTeam.id] || '未提交' }}</p>
              </template>
              <template v-else-if="stage.key === 'practical'">
                <p class="subtle">上场状态</p>
                <p>{{ store.practical.confirmedAt ? '已确认作答' : store.practical.startedAt ? '作答中' : '未开始' }}</p>
                <p class="subtle">用时</p>
                <p>{{ store.practical.usedSeconds != null ? `${store.practical.usedSeconds} 秒` : '未开始' }}</p>
              </template>
              <template v-else>
                <p class="subtle">{{ store.teamStatus(detailTeam.id) }}</p>
              </template>
            </div>
          </div>

          <div v-if="['case', 'practice', 'practical'].includes(stage.key)" class="judge-detail">
            <h3>5 裁判三维评分</h3>
            <table class="table">
              <thead><tr><th>裁判</th><th>故障判断</th><th>处置流程</th><th>专业表述</th><th class="right">个人总分</th></tr></thead>
              <tbody>
                <tr v-for="judge in store.judges" :key="judge.id">
                  <td>{{ judge.name }}</td>
                  <template v-if="store.judgeDims(stage.key, detailTeam.id, judge.id)">
                    <td v-for="(dim, i) in store.judgeDims(stage.key, detailTeam.id, judge.id)" :key="i" class="num">{{ dim }}</td>
                    <td class="right num">{{ store.judgeDims(stage.key, detailTeam.id, judge.id).slice(0, 3).reduce((a, b) => a + b, 0) }}</td>
                  </template>
                  <template v-else>
                    <td colspan="3" class="muted">待打分</td>
                    <td class="right muted">—</td>
                  </template>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="modal-foot">
          <button type="button" class="btn" @click="closeDetail">关闭</button>
        </div>
      </div>
    </div>
  </AppShell>
</template>

<style scoped>
.icon {
  width: 16px;
  height: 16px;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.meta-card {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.meta-card > span {
  color: var(--muted);
  font-size: 11.5px;
}

.meta-card strong {
  font-size: 15px;
  font-weight: 600;
  line-height: 1.4;
}

.meta-card strong em {
  color: var(--muted);
  font-size: 11px;
  font-style: normal;
  font-weight: 400;
}

.meta-card small {
  color: var(--muted);
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.timeline-block {
  margin-bottom: 16px;
}

.control-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(360px, 0.85fr);
  gap: 16px;
  align-items: start;
}

.head-icon {
  width: 17px;
  height: 17px;
  color: var(--teal);
}

.team-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.team-card {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 13px 14px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
  text-align: left;
  transition:
    border-color 0.16s var(--ease),
    box-shadow 0.16s var(--ease),
    transform 0.16s var(--ease);
}

.team-card:hover {
  border-color: var(--teal);
  box-shadow: var(--shadow);
  transform: translateY(-1px);
}

.team-card.is-out {
  opacity: 0.5;
  background: var(--surface-soft);
}

.team-card.is-current {
  border-color: var(--gold);
  box-shadow: 0 0 0 3px rgb(169 118 34 / 0.1);
}

.team-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.team-no {
  color: var(--muted-2);
  font-size: 11px;
}

.team-name {
  font-size: 14px;
  font-weight: 600;
}

.team-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  color: var(--muted);
  font-size: 11.5px;
}

.team-meta b {
  color: var(--brand);
  font-size: 16px;
}

.team-bar {
  height: 4px;
  border-radius: 99px;
  background: var(--surface-mute);
  overflow: hidden;
}

.team-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--teal), #7fc0b6);
  transition: width 0.4s var(--ease);
}

.action-panel .panel-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.action-title {
  font-size: 16px;
  font-weight: 600;
}

.stat-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--muted);
  font-size: 12px;
}

.stat-line b {
  color: var(--brand);
  font-size: 15px;
}

.action-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 2px;
}

.hint-line {
  color: var(--muted);
  font-size: 11.5px;
}

.question-box {
  padding: 13px 14px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface-soft);
}

.question-no {
  color: var(--gold);
  font-size: 11px;
  font-weight: 600;
}

.question-box h3 {
  margin: 5px 0 10px;
  font-size: 14.5px;
  line-height: 1.55;
}

.option-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.option-list li {
  display: flex;
  gap: 8px;
  padding: 6px 9px;
  border: 1px solid transparent;
  border-radius: 7px;
  color: var(--ink-soft);
  font-size: 12.5px;
}

.option-list li b {
  color: var(--brand);
}

.option-list li.is-answer {
  border-color: rgb(47 115 85 / 0.25);
  background: var(--green-soft);
  color: var(--green);
}

.answer-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 11px;
}

.answer-hint .icon {
  width: 13px;
  height: 13px;
}

.buzz-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 9px;
  background: var(--surface-mute);
  color: var(--ink-soft);
  font-size: 12.5px;
}

.buzz-banner small {
  color: var(--muted);
  font-size: 11px;
}

.buzz-banner.is-ok {
  background: var(--green-soft);
  color: var(--green);
}

.buzz-banner.is-bad {
  background: var(--red-soft);
  color: var(--red);
}

.rush-progress {
  display: flex;
  gap: 6px;
}

.rush-dot {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 7px;
  background: var(--surface-mute);
  color: var(--muted);
  font-family: var(--font-num);
  font-size: 10.5px;
}

.rush-dot.is-current {
  background: var(--brand);
  color: #fff;
}

.rush-dot.is-done {
  background: var(--green-soft);
  color: var(--green);
}

.rush-done {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px;
  border-radius: 9px;
  background: var(--green-soft);
  color: var(--green);
  font-size: 12.5px;
}

.call-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 5px;
}

.call-team {
  display: grid;
  grid-template-columns: 24px minmax(0, 1fr) auto;
  align-items: center;
  gap: 7px;
  min-height: 42px;
  padding: 6px 9px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink);
  text-align: left;
  transition:
    border-color 0.16s var(--ease),
    background 0.16s var(--ease);
}

.call-team:not(:disabled):hover {
  border-color: var(--gold);
  background: var(--gold-soft);
}

.call-team.is-out {
  opacity: 1;
  border-style: dashed;
  border-color: #e1e8ec;
  background: #f3f6f8;
}

.call-team.is-out .call-name {
  color: var(--muted);
}

.call-team.is-out .call-state {
  color: #9a8a78;
}

.call-grid.is-locked .call-team:not(.is-current):not(.is-out) {
  opacity: 0.58;
}

.call-team.is-finished {
  border-color: rgb(47 115 85 / 0.2);
  background: var(--green-soft);
}

.call-team.is-current {
  border-color: var(--gold);
  background: var(--gold-soft);
  box-shadow: 0 0 0 3px rgb(169 118 34 / 0.08);
}

.call-no {
  color: var(--muted-2);
  font-size: 10px;
}

.call-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  font-weight: 500;
}

.call-state {
  color: var(--muted);
  font-size: 10px;
  white-space: nowrap;
}

.call-team.is-current .call-state {
  color: var(--gold);
}

.call-team.is-finished .call-state {
  color: var(--green);
}

.queue-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
  max-height: 240px;
  overflow: auto;
}

.queue-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 9px;
  border: 1px solid var(--line);
  border-radius: 8px;
  font-size: 12.5px;
}

.queue-row.is-current {
  border-color: var(--gold);
  background: var(--gold-soft);
}

.queue-row.is-done {
  opacity: 0.6;
}

.queue-no {
  color: var(--muted-2);
  font-size: 10px;
}

.current-box {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface-soft);
}

.current-box strong {
  font-size: 14px;
}

.current-box p {
  font-size: 12px;
}

.judge-row {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 3px;
}

.judge-chip {
  display: grid;
  place-items: center;
  width: 23px;
  height: 23px;
  border-radius: 50%;
  background: var(--surface-mute);
  color: var(--muted-2);
  font-family: var(--font-num);
  font-size: 10px;
}

.judge-chip.is-done {
  background: var(--green-soft);
  color: var(--green);
}

.judge-row b {
  margin-left: auto;
  color: var(--brand);
  font-size: 13px;
}

.midgame-box {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface-soft);
}

.midgame-box strong {
  display: block;
  font-size: 13px;
}

.midgame-box p {
  margin: 3px 0 6px;
  color: var(--muted);
  font-size: 12px;
}

.action-footer {
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.action-footer p {
  margin-top: 6px;
  font-size: 10.5px;
  line-height: 1.5;
}

.practical-table {
  max-height: 220px;
}

.practical-table .input,
.practical-table .select {
  min-width: 78px;
}

.ranking-block {
  margin-top: 16px;
}



.midgame-strip {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 14px;
  padding: 10px 14px;
  border: 1px solid rgb(169 118 34 / 0.24);
  border-radius: 10px;
  background: var(--gold-soft);
  color: var(--gold);
  font-size: 12.5px;
}

.midgame-strip .icon {
  width: 15px;
  height: 15px;
}

.settle-backdrop {
  background: rgb(6 18 26 / 0.72);
}

.settle-modal {
  width: min(920px, 100%);
  padding: 28px;
  border-radius: 20px;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
}

.detail-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 20px;
}

.detail-block h3,
.judge-detail h3 {
  margin-bottom: 8px;
  font-size: 13px;
  color: var(--muted);
  font-weight: 600;
}

.big-score {
  margin: 4px 0;
  color: var(--brand);
  font-size: 32px;
  font-weight: 600;
  line-height: 1.1;
}

.big-score small {
  color: var(--muted);
  font-size: 12px;
  font-weight: 400;
}

.judge-detail {
  margin-top: 20px;
}

@media (max-width: 1200px) {
  .control-grid {
    grid-template-columns: 1fr;
  }

  .action-panel {
    order: -1;
  }
}

@media (max-width: 860px) {
  .meta-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .team-grid {
    grid-template-columns: 1fr;
  }

  .detail-grid {
    grid-template-columns: 1fr;
  }
}

.rush-dot.is-extra {
  border: 1px dashed #c9a45c;
  background: #fffaf0;
}

.rush-overtime-hint {
  margin: -2px 0 8px;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.6;
}
</style>
