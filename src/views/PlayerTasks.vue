<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Box,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Gift,
  Hand,
  Lightbulb,
  Loader2,
  LockKeyhole,
  LogOut,
  Medal,
  Play,
  Send,
  Sparkles,
  Target,
  Timer,
  Trophy,
  UserRound,
  X,
} from '@lucide/vue'
import { useCompetitionStore } from '../stores/competition'
import { useAuthStore } from '../stores/auth'
import { MUST_QUESTIONS, PRACTICAL_TASK } from '../data/mock'
import CountdownRing from '../components/CountdownRing.vue'
import { toast } from '../ui/toast'

const store = useCompetitionStore()
const auth = useAuthStore()
const router = useRouter()

const teamId = computed(() => auth.user?.teamId || store.teams[0].id)
const answers = reactive({})

const team = computed(() => store.teamById(teamId.value) || store.teams[0])
const stage = computed(() => store.stage)
const submitted = computed(() => !!store.must.submitted[teamId.value])
const mustAnswers = computed(() => store.must.answers[teamId.value] || {})
const answeredCount = computed(() => MUST_QUESTIONS.filter((q) => answers[q.id]).length)
const missingCount = computed(() => MUST_QUESTIONS.length - answeredCount.value)
const mustScore = computed(() => store.stageScore('must', teamId.value))

const caseQuestion = computed(() => store.caseQuestionFor(teamId.value))
const caseCurrent = computed(() => store.case.current === teamId.value)
const caseJudging = computed(() => store.case.judging && caseCurrent.value)
const practiceQuestion = computed(() => store.practiceQuestionFor(teamId.value))
const practiceSubmitted = computed(() => !!store.practice.submitted[teamId.value])
const practiceCurrent = computed(() => store.practice.current === teamId.value)
const practiceJudging = computed(() => store.practice.judging && practiceCurrent.value)

const assistUsedCase = computed(() => store.isAssistUsed('case', teamId.value))
const assistUsedPractice = computed(() => store.isAssistUsed('practice', teamId.value))

const clock = computed(() => `${String(Math.floor(store.stageRemaining / 60)).padStart(2, '0')}:${String(store.stageRemaining % 60).padStart(2, '0')}`)
const rushTeam = computed(() => (store.rush.buzzed ? store.teamById(store.rush.buzzed) : null))
const buzzByMe = computed(() => store.rush.buzzed === teamId.value)

const caseProgress = computed(() => {
  if (!caseCurrent.value) return 0
  return store.judgeCount('case', teamId.value)
})
const practiceProgress = computed(() => store.judgeCount('practice', teamId.value))
const practicalProgress = computed(() => store.judgeCount('practical', teamId.value))
const practicalCurrent = computed(() => store.practical.current === teamId.value)
const practicalStarted = computed(() => !!store.practical.startedAt)
const practicalConfirmed = computed(() => !!store.practical.confirmedAt)

const opening = computed(() => {
  const item = store.case.opening
  if (!item || item.teamId !== teamId.value || item.opened) return null
  return item
})

const scoreRows = computed(() =>
  store.stages
    .filter((s) => s.key !== 'break')
    .map((s) => ({
      key: s.key,
      name: s.short,
      score: store.stageScore(s.key, teamId.value),
      counted: s.key === 'must' || s.key === 'rush1' || s.key === 'rush2' || store.judgeComplete(s.key, teamId.value),
    })),
)

watch(
  [teamId, () => stage.value.key],
  () => {
    Object.keys(answers).forEach((key) => delete answers[key])
    Object.assign(answers, mustAnswers.value)
  },
  { immediate: true },
)

function logout() {
  auth.logout()
  toast('已退出登录', 'info')
  router.replace('/login')
}

function choose(questionId, option) {
  if (submitted.value) return
  answers[questionId] = option
}

function submitMust() {
  if (submitted.value) return
  if (missingCount.value > 0) {
    toast(`还有 ${missingCount.value} 题未作答`, 'error')
    return
  }
  const correct = MUST_QUESTIONS.reduce((sum, q) => sum + (answers[q.id] === q.answer ? 1 : 0), 0)
  const result = store.submitMust(teamId.value, answers)
  if (result !== false) {
    toast(`提交成功，客观题答对 ${correct} 题，得 ${correct * 5} 分`, 'success')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

function buzz() {
  if (store.buzzRush(teamId.value)) toast('抢答成功，请口头作答', 'success')
  else toast('本题已被抢答或尚未推题', 'error')
}

function boxOccupant(index) {
  const id = Object.keys(store.case.boxIndex).find((key) => store.case.boxIndex[key] === index)
  return id ? store.teamById(id) : null
}

function isBoxOpened(index) {
  return !!boxOccupant(index)
}

function drawBox(index) {
  if (isBoxOpened(index)) return
  const question = store.drawCaseBox(teamId.value, index)
  if (!question) {
    toast('当前不能抽题，请等待主控叫号', 'error')
    return
  }
  toast(`已开启 ${String(index + 1).padStart(2, '0')} 号盲盒`, 'success')
}

function practiceBoxOccupant(index) {
  const id = Object.keys(store.practice.boxIndex).find((key) => store.practice.boxIndex[key] === index)
  return id ? store.teamById(id) : null
}

function isPracticeBoxOpened(index) {
  return !!practiceBoxOccupant(index)
}

function drawPracticeBox(index) {
  if (isPracticeBoxOpened(index)) return
  const question = store.drawPracticeBox(teamId.value, index)
  if (!question) {
    toast('当前不能抽题，请等待主控叫号', 'error')
    return
  }
  toast(`已开启 ${String(index + 1).padStart(2, '0')} 号盲盒`, 'success')
}

function startAnswering(early = false) {
  if (store.startCaseAnswering(teamId.value)) {
    toast(early ? '已提前结束思考，进入作答' : '已进入作答倒计时', 'info')
  }
}

function startPracticeAnswering() {
  if (store.startPracticeAnswering(teamId.value)) toast('已进入作答倒计时', 'info')
}

function useCaseAssist() {
  if (store.useCaseAssist(teamId.value)) toast('已使用 AI 辅助，本环节得分 ×0.9', 'info')
}

function usePracticeAssist() {
  if (store.usePracticeAssist(teamId.value)) toast('已使用 AI 辅助，本环节得分 ×0.9', 'info')
}

function submitCase() {
  if (store.case.submitted[teamId.value]) return
  if (store.submitCaseAnswer(teamId.value, '（现场口头作答）')) {
    toast('已确认作答完毕，等待 5 名裁判评分', 'success')
  }
}

function submitPractice() {
  if (store.practice.submitted[teamId.value]) return
  if (store.submitPracticeAnswer(teamId.value)) {
    toast('已确认作答完毕，等待 5 名裁判评分', 'success')
  }
}

function startPractical() {
  if (store.startPracticalAnswer(teamId.value)) toast('计时开始，请开始现场实操', 'success')
}

function confirmPractical() {
  if (store.confirmPracticalAnswer(teamId.value)) toast('已确认作答，等待裁判评分', 'success')
}

function optionState(question, key) {
  if (!submitted.value) return ''
  if (key === question.answer) return 'is-correct'
  if (mustAnswers.value[question.id] === key) return 'is-wrong'
  return ''
}
</script>

<template>
  <div class="player-page">
    <header class="player-top">
      <div class="player-brand">
        <img class="player-pcitc" src="/logo-pcitc-white.png" alt="石化盈科 PCITC" />
        <div>
          <strong>{{ store.event.slogan }}</strong>
          <span>{{ store.event.name }} · 我的任务</span>
        </div>
      </div>
      <div class="player-top-right">
        <span class="team-identity">
          <UserRound class="icon" />
          <span>
            <b>{{ team.name }}</b>
            <small>{{ auth.user?.username }}</small>
          </span>
        </span>
        <button type="button" class="player-logout" @click="logout">
          <LogOut class="icon" />
          退出
        </button>
        <span class="stage-chip">{{ store.event.started ? stage.name : '赛前准备' }}</span>
        <span class="timer-pill player-timer" :class="{ 'is-low': store.stageRemaining <= 60 }"><Timer class="icon" />{{ clock }}</span>
      </div>
    </header>

    <main class="player-main">
      <div v-if="!store.event.started" class="state-card">
        <Clock3 class="state-icon" />
        <h1>比赛尚未开始</h1>
        <p>请等待主控在赛事总控开始比赛。</p>
        <a href="/admin/setup" class="btn btn-primary">前往赛事准备</a>
      </div>

      <div v-else-if="team.out" class="state-card" :class="{ 'is-award': !!team.award }">
        <Trophy v-if="team.award" class="state-icon gold" />
        <LockKeyhole v-else class="state-icon" />
        <h1>{{ team.award ? `恭喜获得${team.award}` : '本队已淘汰' }}</h1>
        <p>{{ team.award ? '颁奖名单将在赛后统一公布。' : '感谢参与，最终成绩已同步至现场大屏。' }}</p>
        <div class="award-line">
          <span class="tag is-warn">{{ team.award || '感谢参与' }}</span>
          <span class="subtle">总分 {{ store.totalFor(team) }}</span>
        </div>
      </div>

      <template v-else>
        <div class="player-heading">
          <div>
            <p class="kicker">PLAYER · TASK</p>
            <h1>{{ stage.name }}</h1>
            <p class="subtle">{{ team.name }} · {{ stage.rule }}</p>
          </div>
          <div class="player-badges">
            <span class="tag is-teal">{{ stage.short }}</span>
            <span class="tag">{{ Math.round(stage.duration / 60) }} 分钟</span>
            <span class="tag is-info">本队总分 {{ store.totalFor(team) }}</span>
          </div>
        </div>

        <!-- 必答 -->
        <template v-if="stage.key === 'must'">
          <div v-if="submitted" class="result-banner">
            <div class="result-seal"><CheckCircle2 /></div>
            <div>
              <h2>答卷已提交</h2>
              <p>客观题得分 <b class="num">{{ mustScore }}</b> / 60 · 答对 {{ store.mustCorrectCount(teamId) }} / 12 题</p>
            </div>
          </div>

          <div class="player-layout">
            <section class="panel question-panel">
              <div class="panel-head">
                <h2>必答问卷</h2>
                <span class="tag" :class="submitted ? 'is-ok' : 'is-warn'">{{ submitted ? '已提交' : `${answeredCount} / 12 已作答` }}</span>
              </div>
              <div class="panel-body">
                <div class="question-cards">
                  <article v-for="question in MUST_QUESTIONS" :key="question.id" class="question-card" :class="{ 'is-answered': answers[question.id] }">
                    <div class="question-top">
                      <span class="q-no num">{{ String(question.no).padStart(2, '0') }}</span>
                      <span class="tag">{{ question.type === 'choice' ? '选择题' : '判断题' }}</span>
                      <span class="tag is-info">{{ question.category }}</span>
                    </div>
                    <h3>{{ question.title }}</h3>
                    <div class="option-grid" :class="{ 'is-two': question.type === 'judge' }">
                      <button
                        v-for="(text, key) in question.options"
                        :key="key"
                        type="button"
                        class="option"
                        :class="[optionState(question, key), { 'is-picked': answers[question.id] === key }]"
                        :disabled="submitted"
                        @click="choose(question.id, key)"
                      >
                        <b>{{ key }}</b>
                        <span>{{ text }}</span>
                        <Check v-if="submitted && key === question.answer" class="check" />
                        <X v-else-if="submitted && mustAnswers[question.id] === key" class="check cross" />
                      </button>
                    </div>
                    <p v-if="submitted" class="explain">
                      <b>{{ mustAnswers[question.id] === question.answer ? '回答正确' : '回答错误' }}</b>
                      · 正确答案 {{ question.answer }} · {{ question.explain }}
                    </p>
                  </article>
                </div>
              </div>
            </section>

            <aside class="player-side">
              <section class="panel side-card">
                <div class="panel-head"><h2>提交答卷</h2></div>
                <div class="panel-body">
                  <div class="donut-line">
                    <CountdownRing :seconds="answeredCount" :total="12" :size="112" label="作答进度" mode="count" />
                    <div>
                      <b class="num">{{ answeredCount }}<small>/12</small></b>
                      <p class="subtle">已作答题目</p>
                    </div>
                  </div>
                  <div class="progress"><i :style="{ width: `${(answeredCount / 12) * 100}%` }"></i></div>
                  <p class="hint">
                    <AlertTriangle class="tiny" />
                    提交后不可修改，请确认全部 12 题已作答。
                  </p>
                  <button type="button" class="btn btn-primary btn-lg btn-block" :disabled="submitted" @click="submitMust">
                    <Send class="icon" />{{ submitted ? '已提交' : '提交答卷' }}
                  </button>
                </div>
              </section>

              <section class="panel side-card rules-card">
                <div class="panel-head"><h2>计分说明</h2></div>
                <div class="panel-body">
                  <div class="rule-row"><span>题量</span><b>12 道客观题</b></div>
                  <div class="rule-row"><span>每题</span><b>5 分</b></div>
                  <div class="rule-row"><span>满分</span><b>60 分</b></div>
                  <div class="rule-row"><span>判分</span><b>系统自动</b></div>
                </div>
              </section>
            </aside>
          </div>

          <div v-if="!submitted" class="mobile-submit">
            <div class="mobile-submit-info">
              <b class="num">{{ answeredCount }}<small>/12</small></b>
              <span>已作答，提交后不可修改</span>
            </div>
            <button type="button" class="btn btn-primary" @click="submitMust">
              <Send class="icon" />提交答卷
            </button>
          </div>
        </template>

        <!-- 抢答 -->
        <template v-else-if="stage.kind === 'rush'">
          <section v-if="!store.rush.pushed" class="state-card compact">
            <Hand class="state-icon" />
            <h2>等待主控推题</h2>
            <p>题目推送后，本页会出现抢答按钮。</p>
          </section>

          <div v-else class="rush-layout">
            <section class="panel rush-question-panel">
              <div class="panel-head">
                <div class="row"><Target class="head-icon" /><h2>第 {{ store.rush.index + 1 }} / {{ store.rushCount }} 题</h2></div>
                <span class="tag is-warn">口头抢答</span>
              </div>
              <div class="panel-body">
                <h2 class="rush-title">
                  {{ store.rushStreamTitle }}<span v-if="!store.rushStreamDone" class="stream-caret"></span>
                </h2>
                <p v-if="!Object.keys(store.rushVisibleOptions).length" class="subtle">题目生成中，请稍候…</p>
                <div v-else class="option-list rush-options">
                  <div v-for="(text, key) in store.rushVisibleOptions" :key="key" class="rush-option">
                    <b>{{ key }}</b><span>{{ text }}</span>
                  </div>
                </div>
                <p class="subtle">抢到后请口头作答，等待主控公布正确答案并判定。</p>
              </div>
            </section>

            <aside class="panel rush-side">
              <div class="panel-body">
                <div v-if="!store.rush.buzzed" class="buzz-box">
                  <span class="buzz-kicker">{{ store.rushOptionsComplete ? '抢答器已就绪' : '题目生成中' }}</span>
                  <button type="button" class="buzz-button" :disabled="!store.rushOptionsComplete" @click="buzz">
                    <Hand class="buzz-icon" />
                    <span>{{ store.rushOptionsComplete ? '抢 答' : '等待选项…' }}</span>
                  </button>
                  <p class="subtle">每题仅接受第一支抢到的队伍</p>
                </div>
                <div v-else-if="buzzByMe" class="buzz-result is-mine">
                  <CheckCircle2 class="buzz-result-icon" />
                  <h3>抢答成功</h3>
                  <p>请面向裁判口头作答，等待主控判定。</p>
                  <div v-if="store.rush.confirmed" class="score-flash" :class="store.rush.result">
                    {{ store.rush.result === 'correct' ? `答对 +${store.rushActionScore.right}` : `答错 ${store.rushActionScore.wrong}` }}
                  </div>
                </div>
                <div v-else class="buzz-result">
                  <AlertTriangle class="buzz-result-icon" />
                  <h3>已被抢答</h3>
                  <p><b>{{ rushTeam?.name }}</b> 抢到本题，请等待下一题。</p>
                </div>
              </div>
            </aside>
          </div>
        </template>

        <!-- 案例研判 -->
        <template v-else-if="stage.key === 'case'">
          <section v-if="!caseCurrent" class="state-card compact">
            <Clock3 class="state-icon" />
            <h2>等待主控叫号</h2>
            <p>当前叫号：{{ store.teamById(store.case.current)?.name || '尚未叫号' }} · 本队 {{ store.case.finished[teamId] ? '已完成判分' : '请稍候' }}</p>
          </section>

          <section v-else-if="!store.case.draw[teamId]" class="box-section">
            <div class="box-head">
              <div>
                <p class="kicker">CASE · BLIND BOX</p>
                <h2>请抽取案例盲盒</h2>
                <p class="subtle">8 个盲盒，抽取后不可更换。打开后开始 60 秒思考。</p>
              </div>
              <span class="tag is-warn">{{ team.name }} · 已叫号</span>
            </div>
            <div class="box-grid">
              <button
                v-for="(question, index) in 8"
                :key="index"
                type="button"
                class="blind-box"
                :class="{ 'is-opened': isBoxOpened(index) }"
                :disabled="isBoxOpened(index)"
                @click="drawBox(index)"
              >
                <span class="box-no num">{{ String(index + 1).padStart(2, '0') }}</span>
                <span class="box-mark">{{ isBoxOpened(index) ? '开' : '?' }}</span>
                <small>{{ isBoxOpened(index) ? `${boxOccupant(index)?.name} 已开启` : '未开启' }}</small>
              </button>
            </div>
          </section>

          <div v-else-if="caseJudging" class="state-card compact">
            <Loader2 class="state-icon spin" />
            <h2>作答已提交，等待裁判评分</h2>
            <p>裁判进度 {{ caseProgress }} / 5 · 5 名裁判全部提交后进入下一队</p>
            <div class="judge-dots">
              <span v-for="judge in store.judges" :key="judge.id" :class="{ 'is-done': store.judgeDims('case', teamId, judge.id) }">{{ judge.no }}</span>
            </div>
          </div>

          <div v-else class="case-single">
            <section class="panel oral-main">
              <div class="panel-head">
                <div class="row"><Box class="head-icon" /><h2 class="case-title">{{ caseQuestion?.title }}</h2></div>
                <span class="tag is-warn">盲盒 {{ String((store.case.boxIndex[teamId] ?? 0) + 1).padStart(2, '0') }}</span>
              </div>
              <div class="panel-body">
                <p class="case-text">{{ caseQuestion?.text }}</p>
                <div class="timer-row">
                  <div class="timer-tile" :class="{ 'is-active': store.case.phase === 'thinking' }">
                    <span>思考</span>
                    <b class="num">{{ String(Math.floor(store.caseThinkLeft / 60)).padStart(2, '0') }}:{{ String(store.caseThinkLeft % 60).padStart(2, '0') }}</b>
                    <small>60 秒</small>
                  </div>
                  <div class="timer-tile" :class="{ 'is-active': store.case.phase === 'answering' }">
                    <span>作答</span>
                    <b class="num">{{ String(Math.floor(store.caseAnswerLeft / 60)).padStart(2, '0') }}:{{ String(store.caseAnswerLeft % 60).padStart(2, '0') }}</b>
                    <small>300 秒</small>
                  </div>
                  <div v-if="store.case.phase === 'thinking'" class="case-answer-actions">
                    <button type="button" class="btn btn-primary" @click="startAnswering(false)">
                      进行作答<ArrowRight class="icon" />
                    </button>
                    <button type="button" class="btn btn-ghost" @click="startAnswering(true)">
                      提前作答
                    </button>
                  </div>
                  <span v-if="store.case.timeUp" class="tag is-danger">作答时间已到</span>
                </div>

                <div v-if="assistUsedCase" class="assist-box">
                  <div class="assist-head"><Sparkles class="icon" /><b>AI 辅助已使用</b><span class="tag is-warn">本环节 ×0.9</span></div>
                  <p>{{ caseQuestion?.assistHint }}</p>
                </div>
                <button v-else type="button" class="btn assist-trigger" @click="useCaseAssist">
                  <Sparkles class="icon" />使用 AI 辅助<small>本环节 9 折 · 每队 1 次</small>
                </button>

                <button
                  type="button"
                  class="btn btn-primary btn-lg btn-block"
                  :disabled="store.case.phase === 'thinking' || store.case.submitted[teamId]"
                  @click="submitCase"
                >
                  <CheckCircle2 class="icon" />确认作答完毕
                </button>
              </div>
            </section>
          </div>
        </template>

        <!-- 中场 -->
        <template v-else-if="stage.key === 'break'">
          <section class="break-card">
            <p class="kicker">HALF TIME</p>
            <h2>中场休息</h2>
            <p>第二环节结束，稍作休息后进入实践检验。</p>
            <CountdownRing :seconds="store.stageRemaining" :total="stage.duration" :size="180" label="休息倒计时" />
            <span class="tag is-info">AI 中场分析由主控导入后上屏</span>
          </section>
        </template>

        <!-- 实践检验：与案例同款，3 个盲盒 -->
        <template v-else-if="stage.key === 'practice'">
          <section v-if="!practiceCurrent" class="state-card compact">
            <Clock3 class="state-icon" />
            <h2>等待主控叫号</h2>
            <p>当前叫号：{{ store.teamById(store.practice.current)?.name || '尚未叫号' }} · 本队 {{ store.practice.finished[teamId] ? '已完成判分' : '请稍候' }}</p>
          </section>

          <section v-else-if="!store.practice.draw[teamId]" class="box-section">
            <div class="box-head">
              <div>
                <p class="kicker">PRACTICE · BLIND BOX</p>
                <h2>请抽取实践盲盒</h2>
                <p class="subtle">3 个盲盒，抽取后不可更换。打开后开始 60 秒思考。</p>
              </div>
              <span class="tag is-warn">{{ team.name }} · 已叫号</span>
            </div>
            <div class="box-grid practice-boxes">
              <button
                v-for="index in 3"
                :key="index"
                type="button"
                class="blind-box"
                :class="{ 'is-opened': isPracticeBoxOpened(index - 1) }"
                :disabled="isPracticeBoxOpened(index - 1)"
                @click="drawPracticeBox(index - 1)"
              >
                <span class="box-no num">{{ String(index).padStart(2, '0') }}</span>
                <span class="box-mark">{{ isPracticeBoxOpened(index - 1) ? '开' : '?' }}</span>
                <small>{{ isPracticeBoxOpened(index - 1) ? `${practiceBoxOccupant(index - 1)?.name} 已开启` : '未开启' }}</small>
              </button>
            </div>
          </section>

          <div v-else-if="practiceJudging" class="state-card compact">
            <Loader2 class="state-icon spin" />
            <h2>作答已提交，等待裁判评分</h2>
            <p>裁判进度 {{ practiceProgress }} / 5 · 5 名裁判全部提交后进入下一队</p>
            <div class="judge-dots">
              <span v-for="judge in store.judges" :key="judge.id" :class="{ 'is-done': store.judgeDims('practice', teamId, judge.id) }">{{ judge.no }}</span>
            </div>
          </div>

          <div v-else class="case-single">
            <section class="panel oral-main">
              <div class="panel-head">
                <div class="row"><Box class="head-icon" /><h2 class="case-title">{{ practiceQuestion?.title }}</h2></div>
                <span class="tag is-warn">盲盒 {{ String((store.practice.boxIndex[teamId] ?? 0) + 1).padStart(2, '0') }}</span>
              </div>
              <div class="panel-body">
                <p class="case-text">{{ practiceQuestion?.text }}</p>
                <div class="timer-row">
                  <div class="timer-tile" :class="{ 'is-active': store.practice.phase === 'thinking' }">
                    <span>思考</span>
                    <b class="num">{{ String(Math.floor(store.practiceThinkLeft / 60)).padStart(2, '0') }}:{{ String(store.practiceThinkLeft % 60).padStart(2, '0') }}</b>
                    <small>60 秒</small>
                  </div>
                  <div class="timer-tile" :class="{ 'is-active': store.practice.phase === 'answering' }">
                    <span>作答</span>
                    <b class="num">{{ String(Math.floor(store.practiceAnswerLeft / 60)).padStart(2, '0') }}:{{ String(store.practiceAnswerLeft % 60).padStart(2, '0') }}</b>
                    <small>300 秒</small>
                  </div>
                  <button v-if="store.practice.phase === 'thinking'" type="button" class="btn btn-teal" @click="startPracticeAnswering">
                    立即作答<ArrowRight class="icon" />
                  </button>
                  <span v-if="store.practice.timeUp" class="tag is-danger">作答时间已到</span>
                </div>

                <div v-if="assistUsedPractice" class="assist-box">
                  <div class="assist-head"><Sparkles class="icon" /><b>AI 辅助已使用</b><span class="tag is-warn">本环节 ×0.9</span></div>
                  <p>{{ practiceQuestion?.assistHint }}</p>
                </div>
                <button v-else-if="!practiceSubmitted" type="button" class="btn assist-trigger" @click="usePracticeAssist">
                  <Sparkles class="icon" />使用 AI 辅助<small>本环节 9 折 · 每队 1 次</small>
                </button>

                <button
                  type="button"
                  class="btn btn-primary btn-lg btn-block"
                  :disabled="store.practice.phase === 'thinking' || practiceSubmitted"
                  @click="submitPractice"
                >
                  <CheckCircle2 class="icon" />确认作答完毕
                </button>
              </div>
            </section>
          </div>
        </template>

        <!-- 实操组装：主控推送上场，选手开始/确认 -->
        <template v-else-if="stage.key === 'practical'">
          <section v-if="!practicalCurrent" class="state-card compact">
            <Clock3 class="state-icon" />
            <h2>等待主控推送上场</h2>
            <p>主控推送本队上场后，会显示现场实操题目。</p>
          </section>

          <section v-else class="practical-card">
            <div class="practical-icon"><Gift /></div>
            <p class="kicker">PRACTICAL · 1V1</p>
            <h2>{{ PRACTICAL_TASK.title }}</h2>
            <p>{{ PRACTICAL_TASK.text }}</p>
            <div class="practical-meta">
              <div>
                <span>当前状态</span>
                <b>{{ practicalConfirmed ? '已确认作答' : practicalStarted ? '作答中' : '等待开始' }}</b>
              </div>
              <div v-if="practicalStarted && !practicalConfirmed">
                <span>计时</span>
                <b class="num">{{ store.practicalLeft }} 秒</b>
              </div>
              <div v-if="practicalConfirmed">
                <span>用时</span>
                <b class="num">{{ store.practical.usedSeconds }} 秒</b>
              </div>
              <div>
                <span>裁判进度</span>
                <b>{{ practicalProgress }} / 5</b>
              </div>
            </div>

            <div v-if="!practicalStarted && !practicalConfirmed" class="row" style="margin-top: 12px">
              <button type="button" class="btn btn-primary btn-lg" @click="startPractical">
                <Play class="icon" />进行作答
              </button>
            </div>
            <div v-else-if="practicalStarted && !practicalConfirmed" class="row" style="margin-top: 12px">
              <button type="button" class="btn btn-primary btn-lg" @click="confirmPractical">
                <CheckCircle2 class="icon" />确认作答
              </button>
            </div>
            <div v-else class="submitted-note">
              <Loader2 class="icon spin" />已确认作答，等待 5 名裁判评分
            </div>

            <div class="notice"><AlertTriangle class="icon" />大屏计时由「进行作答」触发；确认后裁判开始打分。</div>
          </section>
        </template>

        <section class="panel score-strip">
          <div class="panel-head"><h2>本队各环节成绩</h2><span class="subtle">总分 {{ store.totalFor(team) }}</span></div>
          <div class="panel-body score-grid">
            <div v-for="row in scoreRows" :key="row.key" class="score-cell" :class="{ 'is-counted': row.counted }">
              <span>{{ row.name }}</span>
              <b class="num">{{ row.counted ? row.score : '—' }}</b>
            </div>
          </div>
        </section>
      </template>
    </main>

    <div v-if="opening" class="opening-overlay">
      <div class="opening-box">
        <span class="opening-no num">{{ String(opening.boxIndex + 1).padStart(2, '0') }}</span>
        <span class="opening-mark">?</span>
        <p>正在开启盲盒…</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.player-page {
  min-height: 100vh;
  background:
    radial-gradient(900px 500px at 100% 0%, rgb(15 116 114 / 0.06), transparent 60%),
    radial-gradient(700px 400px at 0% 100%, rgb(169 118 34 / 0.05), transparent 60%),
    var(--bg);
}

.player-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  min-height: 64px;
  padding: 9px 24px;
  background: linear-gradient(135deg, #173f52, #102a37);
  color: #f2f9fb;
  box-shadow: 0 10px 30px rgb(10 29 39 / 0.15);
}

.player-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.player-logo {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: #f7fbfc;
  overflow: hidden;
  flex: 0 0 auto;
}

.player-logo img {
  width: 31px;
  height: 31px;
  object-fit: contain;
}

.player-brand strong {
  display: block;
  font-size: 14.5px;
  letter-spacing: 0.06em;
}

.player-brand span {
  display: block;
  color: #b9cdd6;
  font-size: 10.5px;
}

.player-pcitc {
  width: auto;
  height: 34px;
  max-width: 110px;
  object-fit: contain;
  flex: 0 0 auto;
}

.player-top-right {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.team-identity {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 4px 10px;
  border: 1px solid rgb(255 255 255 / 0.18);
  border-radius: 8px;
  background: rgb(255 255 255 / 0.06);
}

.team-identity .icon {
  width: 15px;
  height: 15px;
  color: #9ab5c0;
}

.team-identity b {
  display: block;
  color: #eaf4f7;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.2;
}

.team-identity small {
  display: block;
  color: #8fa8b3;
  font-family: var(--font-num);
  font-size: 9.5px;
}

.player-logout {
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

.player-logout:hover {
  background: rgb(255 255 255 / 0.1);
}

.player-logout .icon {
  width: 13px;
  height: 13px;
}

.stage-chip {
  padding: 4px 10px;
  border: 1px solid rgb(255 255 255 / 0.18);
  border-radius: 999px;
  color: #d7e6eb;
  font-size: 11px;
}

.player-timer {
  padding: 4px 10px;
  font-size: 16px;
}

.player-timer .icon {
  width: 14px;
  height: 14px;
}

.player-main {
  width: min(1280px, calc(100% - 44px));
  margin: 0 auto;
  padding: 24px 0 40px;
}

.player-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.kicker {
  color: var(--gold);
  font-family: var(--font-num);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.22em;
}

.player-heading h1 {
  margin-top: 2px;
  font-size: 27px;
  line-height: 1.2;
  font-weight: 600;
}

.player-badges {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.state-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 460px;
  padding: 40px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  text-align: center;
  box-shadow: var(--shadow-sm);
}

.state-card.compact {
  min-height: 360px;
}

.state-card.is-award {
  border-color: rgb(169 118 34 / 0.28);
  background:
    radial-gradient(400px 200px at 50% 0%, rgb(169 118 34 / 0.12), transparent 70%),
    var(--surface);
}

.state-icon {
  width: 38px;
  height: 38px;
  color: var(--teal);
}

.state-icon.gold {
  color: var(--gold);
}

.state-card h1,
.state-card h2 {
  font-size: 22px;
  font-weight: 600;
}

.state-card p {
  max-width: 560px;
  color: var(--muted);
  font-size: 13px;
}

.award-line {
  display: flex;
  align-items: center;
  gap: 10px;
}

.result-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
  padding: 14px 18px;
  border: 1px solid rgb(47 115 85 / 0.22);
  border-radius: 12px;
  background: var(--green-soft);
}

.result-seal {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 50%;
  background: var(--green);
  color: #fff;
}

.result-seal svg {
  width: 21px;
  height: 21px;
}

.result-banner h2 {
  font-size: 16px;
}

.result-banner p {
  color: var(--green);
  font-size: 12.5px;
}

.result-banner b {
  font-size: 22px;
}

.player-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(300px, 0.5fr);
  gap: 16px;
  align-items: start;
}

.player-side {
  display: flex;
  flex-direction: column;
  gap: 14px;
  position: sticky;
  top: 16px;
}

.question-cards {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.question-card {
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  transition: border-color 0.16s var(--ease);
}

.question-card.is-answered {
  border-color: rgb(15 116 114 / 0.28);
}

.question-top {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 7px;
}

.q-no {
  color: var(--muted-2);
  font-size: 11px;
}

.question-card h3 {
  font-size: 15px;
  line-height: 1.6;
  font-weight: 600;
}

.option-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
  margin-top: 11px;
}

.option-grid.is-two {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.option {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 46px;
  padding: 8px 11px;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  background: var(--surface);
  text-align: left;
  color: var(--ink-soft);
  font-size: 12.5px;
  line-height: 1.5;
  transition:
    border-color 0.14s var(--ease),
    background 0.14s var(--ease);
}

.option:hover:not(:disabled) {
  border-color: var(--teal);
}

.option b {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  flex: 0 0 auto;
  border-radius: 6px;
  background: var(--surface-mute);
  color: var(--brand);
  font-family: var(--font-num);
  font-size: 10.5px;
}

.option.is-picked {
  border-color: var(--teal);
  background: var(--teal-soft);
}

.option.is-picked b {
  background: var(--teal);
  color: #fff;
}

.option.is-correct {
  border-color: var(--green);
  background: var(--green-soft);
}

.option.is-correct b {
  background: var(--green);
  color: #fff;
}

.option.is-wrong {
  border-color: var(--red);
  background: var(--red-soft);
}

.check {
  width: 15px;
  height: 15px;
  margin-left: auto;
  color: var(--green);
}

.check.cross {
  color: var(--red);
}

.explain {
  margin-top: 9px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.6;
}

.explain b {
  color: var(--ink-soft);
}

.donut-line {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.donut-line b {
  display: block;
  color: var(--brand);
  font-size: 28px;
  line-height: 1;
}

.donut-line b small {
  color: var(--muted);
  font-size: 12px;
  font-weight: 400;
}

.hint {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin: 10px 0;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.55;
}

.tiny {
  width: 12px;
  height: 12px;
  flex: 0 0 auto;
  margin-top: 2px;
  color: var(--gold);
}

.rule-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
}

.rule-row:last-child {
  border-bottom: 0;
}

.rule-row span {
  color: var(--muted);
}

.rule-row b {
  font-weight: 600;
  text-align: right;
}

.rush-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 0.6fr);
  gap: 16px;
  align-items: start;
}

.head-icon {
  width: 17px;
  height: 17px;
  color: var(--teal);
}

.rush-title {
  font-size: 20px;
  line-height: 1.6;
  font-weight: 600;
}

.rush-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 14px;
}

.rush-option {
  display: flex;
  gap: 9px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface-soft);
  font-size: 12.5px;
  line-height: 1.55;
}

.rush-option b {
  color: var(--brand);
}

.rush-side .panel-body {
  padding: 22px;
}

.buzz-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  text-align: center;
}

.buzz-kicker {
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.1em;
}

.buzz-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 180px;
  height: 180px;
  border: 0;
  border-radius: 50%;
  background:
    radial-gradient(circle at 35% 28%, rgb(255 255 255 / 0.22), transparent 42%),
    linear-gradient(145deg, #d08a3b, #a97622);
  color: #fff;
  box-shadow:
    0 18px 40px rgb(169 118 34 / 0.28),
    inset 0 -6px 14px rgb(120 74 8 / 0.25);
  transition: transform 0.15s var(--ease);
}

.buzz-button:hover {
  transform: scale(1.03);
}

.buzz-button:active {
  transform: scale(0.97);
}

.buzz-icon {
  width: 34px;
  height: 34px;
}

.buzz-button span {
  font-size: 24px;
  font-weight: 600;
  letter-spacing: 0.18em;
}

.buzz-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 30px 0;
  text-align: center;
}

.buzz-result-icon {
  width: 42px;
  height: 42px;
  color: var(--muted);
}

.buzz-result.is-mine .buzz-result-icon {
  color: var(--green);
}

.buzz-result h3 {
  font-size: 19px;
}

.buzz-result p {
  color: var(--muted);
  font-size: 13px;
}

.score-flash {
  margin-top: 8px;
  padding: 8px 18px;
  border-radius: 999px;
  background: var(--green-soft);
  color: var(--green);
  font-size: 20px;
  font-weight: 600;
}

.score-flash.wrong {
  background: var(--red-soft);
  color: var(--red);
}

.box-section {
  padding: 22px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.box-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}

.box-head h2 {
  margin-top: 2px;
  font-size: 24px;
  font-weight: 600;
}

.box-head p {
  margin-top: 4px;
}

.box-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.blind-box {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 150px;
  border: 1px solid var(--line-strong);
  border-radius: 13px;
  background:
    linear-gradient(145deg, #f8fbfc, #eef4f6);
  color: var(--muted);
  transition:
    border-color 0.16s var(--ease),
    transform 0.16s var(--ease),
    box-shadow 0.16s var(--ease);
}

.blind-box:hover:not(:disabled) {
  border-color: var(--gold);
  transform: translateY(-2px);
  box-shadow: var(--shadow);
}

.blind-box.is-opened {
  opacity: 0.52;
  background: var(--surface-soft);
  border-style: dashed;
  cursor: not-allowed;
}

.box-no {
  color: var(--muted-2);
  font-size: 11px;
}

.box-mark {
  color: var(--brand);
  font-family: var(--font-num);
  font-size: 34px;
  font-weight: 600;
  line-height: 1;
}

.blind-box small {
  color: var(--muted);
  font-size: 10.5px;
}

.case-single {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
}

.case-title {
  font-size: clamp(24px, 2.2vw, 34px);
  line-height: 1.4;
  font-weight: 600;
}

.practice-boxes {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.oral-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(300px, 0.55fr);
  gap: 16px;
  align-items: start;
}

.case-text {
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.timer-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 16px 0;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface-soft);
  flex-wrap: wrap;
}

.timer-tile {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 90px;
  padding: 7px 11px;
  border-radius: 8px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.timer-tile.is-active {
  border-color: var(--teal);
  background: var(--teal-soft);
}

.timer-tile span {
  color: var(--muted);
  font-size: 10px;
}

.timer-tile b {
  color: var(--brand);
  font-size: 19px;
  line-height: 1.2;
}

.timer-tile small {
  color: var(--muted-2);
  font-size: 9px;
}

.assist-trigger {
  width: 100%;
  justify-content: flex-start;
  margin: 4px 0 12px;
  border-style: dashed;
  border-color: rgb(169 118 34 / 0.35);
  background: var(--gold-soft);
  color: var(--gold);
}

.assist-trigger small {
  margin-left: auto;
  color: var(--muted);
  font-size: 10.5px;
}

.assist-box {
  margin: 4px 0 12px;
  padding: 12px 14px;
  border: 1px solid rgb(15 116 114 / 0.2);
  border-radius: 10px;
  background: var(--teal-soft);
}

.assist-head {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--teal);
  font-size: 12px;
}

.assist-head .icon {
  width: 15px;
  height: 15px;
}

.assist-head .tag {
  margin-left: auto;
}

.assist-box p {
  margin-top: 6px;
  color: var(--ink-soft);
  font-size: 12.5px;
  line-height: 1.7;
}

.oral-note {
  margin: 6px 0 14px;
  padding: 14px 16px;
  border: 1px solid rgb(15 116 114 / 0.2);
  border-radius: 10px;
  background: var(--teal-soft);
}

.oral-note-head {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--teal);
}

.oral-note-head .icon {
  width: 16px;
  height: 16px;
}

.oral-note-head b {
  font-size: 13px;
}

.oral-note p {
  margin-top: 5px;
  color: var(--ink-soft);
  font-size: 12.5px;
  line-height: 1.7;
}

.answer-field {
  margin-top: 4px;
}

.submitted-note {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  padding: 9px 11px;
  border-radius: 8px;
  background: var(--green-soft);
  color: var(--green);
  font-size: 12px;
}

.spin {
  animation: spin 1.2s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.judge-dots {
  display: flex;
  gap: 6px;
  margin-top: 8px;
}

.judge-dots span {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--surface-mute);
  color: var(--muted);
  font-family: var(--font-num);
  font-size: 10px;
}

.judge-dots span.is-done {
  background: var(--green-soft);
  color: var(--green);
}

.break-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 460px;
  padding: 40px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  text-align: center;
  box-shadow: var(--shadow-sm);
}

.break-card h2 {
  font-size: 34px;
  font-weight: 600;
  letter-spacing: 0.1em;
}

.break-card p {
  color: var(--muted);
}

.practical-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 40px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  text-align: center;
  box-shadow: var(--shadow-sm);
}

.practical-icon {
  display: grid;
  place-items: center;
  width: 58px;
  height: 58px;
  border-radius: 16px;
  background: var(--gold-soft);
  color: var(--gold);
}

.practical-icon svg {
  width: 26px;
  height: 26px;
}

.practical-card h2 {
  font-size: 24px;
  font-weight: 600;
}

.practical-card > p {
  max-width: 680px;
  color: var(--muted);
  font-size: 13.5px;
}

.practical-meta {
  display: flex;
  gap: 0;
  margin-top: 10px;
  border: 1px solid var(--line);
  border-radius: 11px;
  overflow: hidden;
}

.practical-meta > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 24px;
  border-right: 1px solid var(--line);
}

.practical-meta > div:last-child {
  border-right: 0;
}

.practical-meta span {
  color: var(--muted);
  font-size: 10.5px;
}

.practical-meta b {
  font-size: 14px;
}

.notice {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding: 9px 12px;
  border-radius: 8px;
  background: var(--gold-soft);
  color: var(--gold);
  font-size: 12px;
}

.score-strip {
  margin-top: 16px;
}

.score-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  padding: 14px 20px;
}

.score-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 9px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface-soft);
  color: var(--muted);
  font-size: 10.5px;
}

.score-cell b {
  color: var(--ink-soft);
  font-size: 17px;
}

.score-cell.is-counted {
  border-color: rgb(15 116 114 / 0.2);
  background: var(--teal-soft);
}

.score-cell.is-counted b {
  color: var(--teal);
}

.opening-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  background: rgb(6 18 26 / 0.78);
  backdrop-filter: blur(4px);
}

.opening-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  animation: opening 1.4s var(--ease);
}

.opening-no {
  color: #e0b15c;
  font-size: 18px;
  letter-spacing: 0.2em;
}

.opening-mark {
  display: grid;
  place-items: center;
  width: 150px;
  height: 150px;
  border: 1px solid rgb(255 255 255 / 0.24);
  border-radius: 24px;
  background: linear-gradient(145deg, rgb(255 255 255 / 0.1), rgb(255 255 255 / 0.03));
  color: #fff;
  font-family: var(--font-num);
  font-size: 64px;
  animation: flip 1.2s var(--ease) infinite alternate;
}

.opening-box p {
  color: #bcd3dc;
  font-size: 12px;
}

@keyframes opening {
  from {
    opacity: 0;
    transform: scale(0.92);
  }
}

@keyframes flip {
  to {
    transform: rotateY(180deg);
  }
}

@media (max-width: 1080px) {
  .player-layout,
  .oral-layout,
  .rush-layout {
    grid-template-columns: 1fr;
  }

  .player-side {
    position: static;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .player-main {
    width: calc(100% - 24px);
    padding-top: 16px;
  }

  .player-top {
    padding: 9px 12px;
  }

  .player-brand span {
    display: none;
  }

  .option-grid,
  .rush-options {
    grid-template-columns: 1fr;
  }

  .box-grid,
  .practice-boxes {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .score-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .player-side {
    grid-template-columns: 1fr;
  }
}

.stream-caret {
  display: inline-block;
  width: 2px;
  height: 0.9em;
  margin-left: 3px;
  vertical-align: -0.08em;
  background: var(--teal);
  animation: player-stream-blink 1s steps(2, start) infinite;
}

.rush-option {
  animation: player-stream-option 0.55s ease both;
}

.buzz-button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  filter: grayscale(0.2);
}

@keyframes player-stream-blink {
  50% { opacity: 0; }
}

@keyframes player-stream-option {
  from { opacity: 0; transform: translateY(7px); }
  to { opacity: 1; transform: translateY(0); }
}

.case-answer-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
</style>

.mobile-submit {
  display: none;
}

@media (max-width: 1080px) {
  .mobile-submit {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 30;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 16px calc(10px + env(safe-area-inset-bottom));
    border-top: 1px solid var(--line);
    background: rgb(255 255 255 / 0.94);
    backdrop-filter: blur(12px);
    box-shadow: 0 -10px 30px rgb(14 38 50 / 0.08);
  }

  .mobile-submit-info {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  .mobile-submit-info b {
    color: var(--brand);
    font-size: 20px;
    line-height: 1;
  }

  .mobile-submit-info b small {
    color: var(--muted);
    font-size: 11px;
    font-weight: 400;
  }

  .mobile-submit-info span {
    color: var(--muted);
    font-size: 10px;
  }

  .player-main {
    padding-bottom: 100px;
  }
}
