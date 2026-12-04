import { defineStore } from 'pinia'
import {
  CASE_QUESTIONS,
  EVENT,
  JUDGES,
  MUST_QUESTIONS,
  PRACTICE_QUESTIONS,
  PRACTICAL_TASK,
  RUSH_QUESTIONS,
  STAGES,
  TEAMS,
} from '../data/mock'

const round1 = (n) => Math.round((Number(n) || 0) * 10) / 10
const clamp = (n, min, max) => Math.min(max, Math.max(min, Number(n) || 0))

function createCaseState() {
  return {
    queue: [],
    index: 0,
    current: null,
    called: false,
    phase: 'idle', // idle | thinking | answering | done
    draw: {},
    boxIndex: {},
    answers: {},
    submitted: {},
    assist: {},
    finished: {},
    judging: false,
    complete: false,
    timeUp: false,
    thinkEndsAt: null,
    answerEndsAt: null,
    opening: null,
  }
}

function createPracticeState() {
  return {
    queue: [],
    index: 0,
    current: null,
    called: false,
    phase: 'idle',
    draw: {},
    boxIndex: {},
    answers: {},
    submitted: {},
    assist: {},
    finished: {},
    judging: false,
    complete: false,
    timeUp: false,
    thinkEndsAt: null,
    answerEndsAt: null,
    opening: null,
  }
}

function createRushState() {
  return {
    index: 0,
    pushed: false,
    buzzed: null,
    revealed: false,
    result: null,
    confirmed: false,
    complete: false,
    overtime: false,
    maxed: false,
    streamPos: 0,
    optionCount: 0,
    streamStartedAt: null,
    history: [],
  }
}

function createPracticalState() {
  return {
    queue: [],
    index: 0,
    current: null,
    time: {},
    result: {},
    finished: {},
    judging: false,
    complete: false,
    startedAt: null,
    endsAt: null,
    confirmedAt: null,
    usedSeconds: null,
    timeUp: false,
    timeLimit: 180,
  }
}

function shuffle(list) {
  const arr = [...list]
  for (let i = arr.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
  }
  return arr
}

export const useCompetitionStore = defineStore('competition', {
  state: () => ({
    rev: 1,
    now: Date.now(),
    event: { ...EVENT, started: false, finished: false, published: false },
    teams: TEAMS.map((t) => ({
      ...t,
      out: false,
      award: '',
      scores: { must: null, rush1: null, rush2: null },
    })),
    judges: JUDGES.map((j) => ({ ...j })),
    stages: STAGES.map((s) => ({ ...s })),
    stageIndex: 0,
    stageEndsAt: null,
    stagePausedRemaining: null,
    timerRunning: false,
    settledStages: [],

    must: { submitted: {}, answers: {} },
    rush: createRushState(),
    case: createCaseState(),
    practice: createPracticeState(),
    practical: createPracticalState(),

    judgeScores: {},
    settlement: null,
    finalRows: null,
    midgame: null,
    awards: { org: [], model: '', teacher: '' },
    rosterLocked: false,
    setupTab: 'teams',
  }),

  getters: {
    stage: (state) => state.stages[state.stageIndex] || state.stages[0],
    nextStage: (state) => state.stages[state.stageIndex + 1] || null,
    isFinalStage() {
      return !!this.stage?.final
    },
    stageRemaining(state) {
      if (state.timerRunning && state.stageEndsAt) {
        return Math.max(0, Math.ceil((state.stageEndsAt - state.now) / 1000))
      }
      if (state.stagePausedRemaining != null) return state.stagePausedRemaining
      if (state.event.started && state.stageEndsAt == null && !state.timerRunning) return 0
      return this.stage?.duration || 0
    },
    activeTeams(state) {
      return state.teams.filter((t) => !t.out)
    },
    visibleTeams(state) {
      if (state.event.finished) return state.teams
      return state.teams.filter((t) => !t.out)
    },
    teamById: (state) => (id) => state.teams.find((t) => t.id === id) || null,
    judgeById: (state) => (id) => state.judges.find((j) => j.id === id) || null,
    teamNo: (state) => (team) => state.teams.findIndex((t) => t.id === team.id) + 1,

    rushQuestions() {
      return RUSH_QUESTIONS.filter((q) => q.stage === this.stage.key)
    },
    rushQuestion() {
      return this.rushQuestions[this.rush.index] || null
    },
    rushCount() {
      return this.rushQuestions.length
    },
    rushBaseCount() {
      return this.stage.questionCount || 5
    },
    rushMaxCount() {
      return this.rushQuestions.length || 10
    },
    rushCutoffTie(state) {
      if (this.stage.key !== 'rush1') return false
      if (state.rush.index < this.rushBaseCount - 1) return false
      const eliminate = Number(this.stage.eliminate) || 0
      if (!eliminate) return false
      const rows = [...this.activeTeams].sort((a, b) => {
        const diff = (b.scores.rush1 || 0) - (a.scores.rush1 || 0)
        return diff || a.no - b.no
      })
      const boundary = rows.length - eliminate - 1
      if (boundary < 0 || boundary + 1 >= rows.length) return false
      return (rows[boundary].scores.rush1 || 0) === (rows[boundary + 1].scores.rush1 || 0)
    },
    rushActionScore() {
      return {
        right: this.stage.scoreRight ?? 20,
        wrong: this.stage.scoreWrong ?? -10,
      }
    },
    rushStreamTitle() {
      const q = this.rushQuestion
      if (!q) return ''
      if (this.rush.revealed || this.rush.confirmed) return q.title
      return q.title.slice(0, Math.min(this.rush.streamPos || 0, q.title.length))
    },
    rushStreamDone() {
      const q = this.rushQuestion
      if (!q) return false
      return (this.rush.streamPos || 0) >= q.title.length || this.rush.revealed || this.rush.confirmed
    },
    rushVisibleOptions() {
      const q = this.rushQuestion
      if (!q) return {}
      if (this.rush.revealed || this.rush.confirmed) return q.options
      return Object.fromEntries(Object.entries(q.options).slice(0, this.rush.optionCount || 0))
    },
    rushOptionsComplete() {
      const q = this.rushQuestion
      if (!q) return false
      return (this.rush.optionCount || 0) >= Object.keys(q.options).length || this.rush.revealed || this.rush.confirmed
    },

    caseQuestionFor: (state) => (teamId) => CASE_QUESTIONS.find((q) => q.id === state.case.draw[teamId]) || null,
    practiceQuestionFor: (state) => (teamId) =>
      PRACTICE_QUESTIONS.find((q) => q.id === state.practice.draw[teamId]) || null,

    caseThinkLeft(state) {
      if (state.case.phase !== 'thinking' || !state.case.thinkEndsAt) return 0
      return Math.max(0, Math.ceil((state.case.thinkEndsAt - state.now) / 1000))
    },
    caseAnswerLeft(state) {
      if (state.case.phase !== 'answering' || !state.case.answerEndsAt) return 0
      return Math.max(0, Math.ceil((state.case.answerEndsAt - state.now) / 1000))
    },
    practiceThinkLeft(state) {
      if (state.practice.phase !== 'thinking' || !state.practice.thinkEndsAt) return 0
      return Math.max(0, Math.ceil((state.practice.thinkEndsAt - state.now) / 1000))
    },
    practiceAnswerLeft(state) {
      if (state.practice.phase !== 'answering' || !state.practice.answerEndsAt) return 0
      return Math.max(0, Math.ceil((state.practice.answerEndsAt - state.now) / 1000))
    },
    practicalLeft(state) {
      if (!state.practical.startedAt || !state.practical.endsAt) return 0
      return Math.max(0, Math.ceil((state.practical.endsAt - state.now) / 1000))
    },
    settlementRemaining(state) {
      if (!state.settlement) return 0
      return Math.max(0, Math.ceil((state.settlement.endsAt - state.now) / 1000))
    },

    mustSubmittedCount(state) {
      return Object.keys(state.must.submitted).length
    },
    allMustSubmitted() {
      return this.activeTeams.every((t) => this.must.submitted[t.id])
    },
    mustCorrectCount: (state) => (teamId) => {
      const answers = state.must.answers[teamId] || {}
      return MUST_QUESTIONS.filter((q) => answers[q.id] === q.answer).length
    },
    judgeCount: (state) => (stageKey, teamId) =>
      state.judges.filter((j) => Array.isArray(state.judgeScores[`${stageKey}:${teamId}:${j.id}`])).length,
    judgeDims: (state) => (stageKey, teamId, judgeId) =>
      state.judgeScores[`${stageKey}:${teamId}:${judgeId}`] || null,
    judgeAvg(state) {
      return (stageKey, teamId) => {
        const list = state.judges
          .map((j) => state.judgeScores[`${stageKey}:${teamId}:${j.id}`])
          .filter((dims) => Array.isArray(dims))
        if (!list.length) return null
        const sum = list.reduce((acc, dims) => acc + dims.slice(0, 3).reduce((a, b) => a + b, 0), 0)
        return sum / list.length
      }
    },
    judgeComplete: (state) => (stageKey, teamId) =>
      state.judges.every((j) => Array.isArray(state.judgeScores[`${stageKey}:${teamId}:${j.id}`])),
    isAssistUsed: (state) => (stageKey, teamId) =>
      stageKey === 'case' ? !!state.case.assist[teamId] : stageKey === 'practice' ? !!state.practice.assist[teamId] : false,

    stageScore() {
      return (stageKey, teamId) => {
        const team = this.teamById(teamId)
        if (!team) return 0
        if (stageKey === 'must') return round1(team.scores.must || 0)
        if (stageKey === 'rush1' || stageKey === 'rush2') return round1(team.scores[stageKey] || 0)
        if (stageKey === 'case' || stageKey === 'practice' || stageKey === 'practical') {
          if (!this.judgeComplete(stageKey, teamId)) return 0
          const avg = this.judgeAvg(stageKey, teamId) || 0
          const discounted = stageKey !== 'practical' && this.isAssistUsed(stageKey, teamId) ? avg * 0.9 : avg
          return round1(discounted)
        }
        return 0
      }
    },
    firstRoundTotal() {
      return (teamId) => round1(this.stageScore('must', teamId) + this.stageScore('rush1', teamId))
    },
    totalFor() {
      return (teamOrId) => {
        const teamId = typeof teamOrId === 'string' ? teamOrId : teamOrId?.id
        if (!teamId) return 0
        if (this.stageIndex >= 5 || this.event.finished) {
          return round1(this.stageScore('rush2', teamId) + this.stageScore('practical', teamId))
        }
        return round1(
          this.stageScore('must', teamId) +
            this.stageScore('rush1', teamId) +
            this.stageScore('case', teamId) +
            this.stageScore('practice', teamId),
        )
      }
    },
    ranking() {
      const rows = this.visibleTeams.map((team) => ({ team, total: this.totalFor(team) }))
      rows.sort((a, b) => {
        if (b.total !== a.total) return b.total - a.total
        const first = this.firstRoundTotal(b.team.id) - this.firstRoundTotal(a.team.id)
        if (first !== 0) return first
        return a.team.no - b.team.no
      })
      return rows.map((row, index) => ({ ...row, rank: index + 1 }))
    },
    finalRanking(state) {
      const order = { 金奖: 0, 银奖: 1, 铜奖: 2, '': 9 }
      const rows = state.teams.map((team) => ({
        team,
        total: this.totalFor(team),
        award: team.award,
      }))
      rows.sort((a, b) => (order[a.award] ?? 9) - (order[b.award] ?? 9) || b.total - a.total || a.team.no - b.team.no)
      return rows.map((row, index) => ({ ...row, rank: index + 1 }))
    },
    allCaseJudged(state) {
      return state.case.queue.length > 0 && state.case.queue.every((id) => this.judgeComplete('case', id))
    },
    allPracticeJudged(state) {
      return state.practice.queue.length > 0 && state.practice.queue.every((id) => this.judgeComplete('practice', id))
    },
    allPracticeSubmitted(state) {
      return state.practice.queue.length > 0 && state.practice.queue.every((id) => state.practice.submitted[id])
    },
    allPracticalJudged(state) {
      return state.practical.queue.length > 0 && state.practical.queue.every((id) => this.judgeComplete('practical', id))
    },
    canSettle(state) {
      if (!this.stage?.checkpoint || state.settlement || state.event.finished) return false
      if (this.stage.key === 'rush1') {
        return state.rush.complete
      }
      if (this.stage.key === 'case') return !!state.case.complete
      if (this.stage.key === 'practice') return !!state.practice.complete
      if (this.stage.key === 'practical') return !!state.practical.complete
      return false
    },
    canAdvance(state) {
      if (state.settlement || state.event.finished) return false
      if (this.stage?.checkpoint && !state.settledStages.includes(this.stage.key)) return false
      if (this.stage.key === 'must' && !this.allMustSubmitted) return false
      if (this.stage.kind === 'rush' && !state.rush.complete) return false
      return state.stageIndex < state.stages.length - 1
    },
    teamStatus(state) {
      return (teamId) => {
        const team = state.teams.find((t) => t.id === teamId)
        if (!team) return '—'
        if (team.out) return team.award ? `已获${team.award}` : '已淘汰'
        const stage = this.stage
        if (!state.event.started) return '待开始'
        if (stage.key === 'must') return state.must.submitted[teamId] ? '已提交' : '作答中'
        if (stage.kind === 'rush') {
          if (state.rush.buzzed === teamId) return state.rush.confirmed ? '已判定' : '抢答成功'
          return state.rush.confirmed ? '本题结束' : state.rush.pushed ? '等待抢答' : '待推题'
        }
        if (stage.key === 'case') {
          if (state.case.current !== teamId) {
            return state.case.finished[teamId] ? '已判分' : '待叫号'
          }
          if (state.case.judging) return '判分中'
          if (!state.case.draw[teamId]) return '待抽题'
          if (state.case.phase === 'done') return '待判分'
          if (state.case.phase === 'thinking') return '思考中'
          if (state.case.phase === 'answering') return '作答中'
          return '已叫号'
        }
        if (stage.key === 'practice') {
          if (state.practice.current !== teamId) {
            return state.practice.finished[teamId] ? '已判分' : '待叫号'
          }
          if (state.practice.judging) return '判分中'
          if (!state.practice.draw[teamId]) return '待抽题'
          if (state.practice.phase === 'done') return '待判分'
          if (state.practice.phase === 'thinking') return '思考中'
          if (state.practice.phase === 'answering') return '作答中'
          return '已叫号'
        }
        if (stage.key === 'break') return '中场休息'
        if (stage.key === 'practical') {
          if (state.practical.current !== teamId) {
            return state.practical.finished[teamId] ? '已评分' : '待上场'
          }
          if (!state.practical.startedAt && !state.practical.confirmedAt) return '已上场'
          if (state.practical.startedAt && !state.practical.confirmedAt) return '作答中'
          if (state.practical.confirmedAt && !this.judgeComplete('practical', teamId)) return '评分中'
          return '已评分'
        }
        return '进行中'
      }
    },
    currentJudgeTeam(state) {
      if (!state.event.started) return null
      if (this.stage.key === 'case') return state.case.judging ? state.case.current : null
      if (this.stage.key === 'practice') return state.practice.judging ? state.practice.current : null
      if (this.stage.key === 'practical') return state.practical.judging ? state.practical.current : null
      return null
    },
  },

  actions: {
    /* ========== 生命周期 ========== */
    startEvent() {
      this.event.started = true
      this.event.finished = false
      this.event.published = false
      this.settledStages = []
      this.finalRows = null
      this.enterStage(0)
    },

    resetEvent() {
      this.$reset()
      this.now = Date.now()
    },

    enterStage(index) {
      const safeIndex = Math.min(Math.max(Number(index) || 0, 0), this.stages.length - 1)
      const stage = this.stages[safeIndex]
      this.stageIndex = safeIndex
      this.stageEndsAt = this.now + stage.duration * 1000
      this.stagePausedRemaining = null
      this.timerRunning = true
      this.settlement = null

      if (stage.kind === 'rush') {
        this.rush = createRushState()
        this.activeTeams.forEach((team) => {
          team.scores[stage.key] = 0
        })
      }

      if (stage.key === 'case') {
        const caseState = createCaseState()
        caseState.queue = this.activeTeams.map((t) => t.id)
        this.case = caseState
      }

      if (stage.key === 'practice') {
        const practiceState = createPracticeState()
        practiceState.queue = this.activeTeams.map((t) => t.id)
        this.practice = practiceState
      }

      if (stage.key === 'practical') {
        const practical = createPracticalState()
        practical.queue = this.activeTeams.map((t) => t.id)
        // 巅峰对决从零开始：清掉本环节旧判分和两队本环节得分
        this.activeTeams.forEach((team) => {
          team.scores.practical = 0
          this.judges.forEach((judge) => {
            delete this.judgeScores[`practical:${team.id}:${judge.id}`]
          })
        })
        this.practical = practical
      }
    },

    advanceStage() {
      if (!this.canAdvance) return false
      if (this.stageIndex >= this.stages.length - 1) {
        this.event.finished = true
        this.timerRunning = false
        return false
      }
      this.enterStage(this.stageIndex + 1)
      return true
    },

    pauseTimer() {
      if (!this.timerRunning) return
      this.stagePausedRemaining = this.stageRemaining
      this.timerRunning = false
      this.stageEndsAt = null
    },

    resumeTimer() {
      if (this.timerRunning || this.event.finished) return
      const remain = this.stagePausedRemaining ?? this.stage.duration
      this.stageEndsAt = this.now + remain * 1000
      this.stagePausedRemaining = null
      this.timerRunning = true
    },

    resetTimer() {
      this.stagePausedRemaining = null
      this.stageEndsAt = this.now + this.stage.duration * 1000
      this.timerRunning = true
    },

    tick() {
      const now = Date.now()
      this.now = now
      let changed = false

      if (this.stage.kind === 'rush' && this.rush.pushed && !this.rush.confirmed && this.rush.streamStartedAt) {
        const question = this.rushQuestion
        if (question) {
          const elapsed = Math.max(0, now - this.rush.streamStartedAt)
          const chars = Math.floor(elapsed / 240)
          const streamPos = Math.min(question.title.length, chars)
          if (streamPos !== this.rush.streamPos) {
            this.rush.streamPos = streamPos
            changed = true
          }
          const optionTotal = Object.keys(question.options).length
          let visible = 0
          if (streamPos >= question.title.length) {
            const optionElapsed = elapsed - question.title.length * 240 - 500
            visible = optionElapsed < 0 ? 0 : Math.min(optionTotal, Math.floor(optionElapsed / 2000) + 1)
          }
          if (visible !== this.rush.optionCount) {
            this.rush.optionCount = visible
            changed = true
          }
        }
      }

      if (this.timerRunning && this.stageEndsAt && now >= this.stageEndsAt) {
        this.timerRunning = false
        this.stageEndsAt = null
        changed = true
      }

      if (this.stage.key === 'case' && this.case.current) {
        if (this.case.phase === 'thinking' && this.case.thinkEndsAt && now >= this.case.thinkEndsAt) {
          this.case.phase = 'answering'
          this.case.thinkEndsAt = null
          this.case.answerEndsAt = now + 300 * 1000
          changed = true
        }
        if (this.case.phase === 'answering' && this.case.answerEndsAt && now >= this.case.answerEndsAt) {
          this.case.answerEndsAt = null
          this.case.timeUp = true
          changed = true
        }
      }

      if (this.stage.key === 'practice' && this.practice.current) {
        if (this.practice.phase === 'thinking' && this.practice.thinkEndsAt && now >= this.practice.thinkEndsAt) {
          this.practice.phase = 'answering'
          this.practice.thinkEndsAt = null
          this.practice.answerEndsAt = now + 300 * 1000
          changed = true
        }
        if (this.practice.phase === 'answering' && this.practice.answerEndsAt && now >= this.practice.answerEndsAt) {
          this.practice.answerEndsAt = null
          this.practice.timeUp = true
          changed = true
        }
      }

      if (this.practice.opening && !this.practice.opening.opened && now >= this.practice.opening.revealAt) {
        this.practice.opening.opened = true
        changed = true
      }

      if (this.stage.key === 'practical' && this.practical.startedAt && !this.practical.confirmedAt) {
        if (this.practical.endsAt && now >= this.practical.endsAt) {
          this.practical.timeUp = true
          changed = true
        }
      }

      if (this.case.opening && !this.case.opening.opened && now >= this.case.opening.revealAt) {
        this.case.opening.opened = true
        changed = true
      }

      if (this.settlement && now >= this.settlement.endsAt && !this.settlement.applied) {
        this.settlement.applied = true
        changed = true
      }

      if (changed) this.rev += 1
    },

    applySettlementAdvance() {
      if (!this.settlement) return
      const settlement = this.settlement
      this.settlement = null
      if (settlement.final) {
        this.event.finished = true
        this.timerRunning = false
        this.stageEndsAt = null
        this.finalRows = this.finalRows || settlement.rows
      } else {
        this.enterStage(Math.min(this.stageIndex + 1, this.stages.length - 1))
      }
    },

    revealSettlement() {
      if (!this.settlement) return false
      this.settlement.applied = true
      return true
    },

    skipSettlement() {
      this.applySettlementAdvance()
    },

    settleStage() {
      if (!this.canSettle) return null
      const stage = this.stage
      const rows = this.ranking.map((row) => ({
        teamId: row.team.id,
        name: row.team.name,
        total: row.total,
        rank: row.rank,
        out: false,
        award: '',
      }))

      let final = false
      if (stage.key === 'rush1') {
        rows.slice(-3).forEach((row) => {
          row.out = true
          row.award = '铜奖'
        })
      } else if (stage.key === 'case') {
        rows.slice(-2).forEach((row) => {
          row.out = true
          row.award = '铜奖'
        })
      } else if (stage.key === 'practice') {
        const last = rows[rows.length - 1]
        if (last) {
          last.out = true
          last.award = '银奖'
        }
      } else if (stage.key === 'practical') {
        final = true
        if (rows[0]) {
          rows[0].award = '金奖'
          rows[0].out = true
        }
        if (rows[1]) {
          rows[1].award = '银奖'
          rows[1].out = true
        }
      }

      rows.forEach((row) => {
        const team = this.teams.find((t) => t.id === row.teamId)
        if (!team) return
        if (row.out) team.out = true
        if (row.award) team.award = row.award
      })

      this.settledStages.push(stage.key)

      if (final) {
        this.event.finished = true
        this.finalRows = this.buildFinalRows(rows)
      }

      this.timerRunning = false
      this.stageEndsAt = null
      const nextStage = this.stages[this.stageIndex + 1]
      this.settlement = {
        id: `${Date.now()}-${stage.key}`,
        stageKey: stage.key,
        stageName: stage.name,
        final,
        rows: final ? this.finalRows : rows,
        nextName: final ? '最终成绩' : nextStage?.short || '下一环节',
        endsAt: this.now + 8000,
        applied: false,
      }
      return this.settlement
    },

    buildFinalRows(rows) {
      const order = { 金奖: 0, 银奖: 1, 铜奖: 2 }
      const all = this.teams.map((team) => {
        const row = rows.find((r) => r.teamId === team.id)
        return {
          teamId: team.id,
          name: team.name,
          total: row ? row.total : null,
          award: team.award,
          out: true,
          rank: 0,
        }
      })
      all.sort((a, b) => (order[a.award] ?? 9) - (order[b.award] ?? 9) || b.total - a.total)
      all.forEach((row, index) => {
        row.rank = index + 1
      })
      return all
    },

    /* ========== 必答 ========== */
    submitMust(teamId, answers) {
      const team = this.teamById(teamId)
      if (!team || team.out || this.must.submitted[teamId]) return false
      const normalized = {}
      let correct = 0
      MUST_QUESTIONS.forEach((q) => {
        const value = answers?.[q.id] || ''
        if (value) normalized[q.id] = value
        if (value === q.answer) correct += 1
      })
      this.must.answers = { ...this.must.answers, [teamId]: normalized }
      this.must.submitted = { ...this.must.submitted, [teamId]: true }
      team.scores.must = correct * 5
      return correct
    },

    simulateMustSubmissions() {
      this.activeTeams.forEach((team) => {
        if (this.must.submitted[team.id]) return
        const answers = {}
        MUST_QUESTIONS.forEach((q, index) => {
          const wrong = (team.no + index) % 5 === 0
          const keys = Object.keys(q.options)
          answers[q.id] = wrong ? keys.find((k) => k !== q.answer) : q.answer
        })
        this.submitMust(team.id, answers)
      })
    },


    /* ========== 抢答 ========== */
    pushRush() {
      if (this.stage.kind !== 'rush') return false
      const count = this.rushMaxCount
      if (!count) return false
      if (this.rush.confirmed) {
        if (this.rush.index >= count - 1) return false
        if (this.rush.index >= this.rushBaseCount - 1 && !this.rushCutoffTie) return false
        this.rush.index += 1
      } else if (this.rush.pushed) {
        return false
      }
      this.rush.pushed = true
      this.rush.buzzed = null
      this.rush.revealed = false
      this.rush.result = null
      this.rush.confirmed = false
      this.rush.complete = false
      this.rush.streamPos = 0
      this.rush.optionCount = 0
      this.rush.streamStartedAt = this.now
      return true
    },

    buzzRush(teamId) {
      if (this.stage.kind !== 'rush') return false
      if (!this.rush.pushed || this.rush.buzzed || this.rush.confirmed) return false
      if (!this.rushOptionsComplete) return false
      const team = this.teamById(teamId)
      if (!team || team.out) return false
      this.rush.buzzed = teamId
      return true
    },

    revealRush() {
      if (!this.rush.buzzed) return false
      this.rush.revealed = true
      this.completeRushStream()
      return true
    },

    completeRushStream() {
      const q = this.rushQuestion
      if (!q) return
      this.rush.streamPos = q.title.length
      this.rush.optionCount = Object.keys(q.options).length
      this.rush.streamStartedAt = this.rush.streamStartedAt || this.now
    },

    skipRush() {
      if (!this.rush.pushed || this.rush.buzzed || this.rush.confirmed) return false
      this.rush.history.push({
        index: this.rush.index + 1,
        teamId: null,
        teamName: '无人抢答',
        delta: 0,
        result: 'none',
      })
      this.rush.revealed = false
      this.rush.result = 'none'
      this.rush.confirmed = true
      this.completeRushStream()
      this.updateRushCompletion()
      return true
    },

    updateRushCompletion() {
      const baseDone = this.rush.index >= this.rushBaseCount - 1
      if (!baseDone) {
        this.rush.complete = false
        return
      }
      // 原型规则：5 题推完即可结算；淘汰线并列时额外题是可选加赛，不阻塞结算。
      this.rush.complete = true
      this.rush.overtime = this.rush.index >= this.rushBaseCount
      this.rush.maxed = Boolean(this.rushCutoffTie && this.rush.index >= this.rushMaxCount - 1)
    },

    confirmRush(ok) {
      if (!this.rush.buzzed || !this.rush.revealed || this.rush.confirmed) return false
      const team = this.teamById(this.rush.buzzed)
      if (!team) return false
      const { right, wrong } = this.rushActionScore
      const delta = ok ? right : wrong
      const key = this.stage.key
      team.scores[key] = round1((team.scores[key] || 0) + delta)
      this.rush.result = ok ? 'correct' : 'wrong'
      this.rush.confirmed = true
      this.completeRushStream()
      this.rush.history.push({
        index: this.rush.index + 1,
        teamId: team.id,
        teamName: team.name,
        delta,
        result: ok ? 'correct' : 'wrong',
      })
      this.updateRushCompletion()
      return true
    },

    /* ========== 案例研判 ========== */
    callCaseTeam(teamId) {
      if (this.stage.key !== 'case' || this.case.judging) return false
      if (this.case.current) return false
      const team = this.teamById(teamId)
      if (!team || team.out || this.case.finished[teamId]) return false
      if (this.case.current === teamId) return true
      this.case.index = Math.max(0, this.case.queue.indexOf(teamId))
      this.case.current = teamId
      this.case.called = true
      this.case.phase = 'idle'
      this.case.thinkEndsAt = null
      this.case.answerEndsAt = null
      this.case.timeUp = false
      this.case.opening = null
      return true
    },

    callNextCaseTeam() {
      if (this.case.current || this.case.judging) return false
      const nextId = this.case.queue[this.case.index]
      if (!nextId) return false
      return this.callCaseTeam(nextId)
    },

    drawCaseBox(teamId, boxIndex = null) {
      if (this.stage.key !== 'case') return null
      if (this.case.current !== teamId || !this.case.called || this.case.judging) return null
      if (this.case.draw[teamId] || this.case.phase !== 'idle') return null
      const used = new Set(Object.values(this.case.draw))
      let question = null
      if (boxIndex != null) {
        const candidate = CASE_QUESTIONS[boxIndex]
        if (candidate && !used.has(candidate.id)) question = candidate
      } else {
        const pool = CASE_QUESTIONS.filter((q) => !used.has(q.id))
        question = pool[Math.floor(Math.random() * pool.length)]
      }
      if (!question) return null
      this.case.draw[teamId] = question.id
      this.case.boxIndex[teamId] = question.boxNo - 1
      this.case.phase = 'thinking'
      this.case.thinkEndsAt = this.now + 60 * 1000
      this.case.answerEndsAt = null
      this.case.opening = {
        teamId,
        boxIndex: question.boxNo - 1,
        opened: false,
        revealAt: this.now + 1400,
      }
      return question
    },

    startCaseAnswering(teamId) {
      if (this.case.current !== teamId || this.case.phase !== 'thinking') return false
      this.case.phase = 'answering'
      this.case.thinkEndsAt = null
      this.case.answerEndsAt = this.now + 300 * 1000
      this.case.opening = null
      return true
    },

    useCaseAssist(teamId) {
      if (this.stage.key !== 'case' || !this.case.draw[teamId] || this.case.assist[teamId] || this.case.submitted[teamId]) return false
      this.case.assist[teamId] = true
      return true
    },

    submitCaseAnswer(teamId, text) {
      if (this.stage.key !== 'case' || this.case.current !== teamId) return false
      if (this.case.submitted[teamId]) return false
      this.case.answers[teamId] = String(text || '').trim()
      this.case.submitted[teamId] = true
      this.case.phase = 'done'
      this.case.judging = true
      this.case.thinkEndsAt = null
      this.case.answerEndsAt = null
      this.case.opening = null
      return true
    },

    forceSubmitCase() {
      const teamId = this.case.current
      if (!teamId || this.case.submitted[teamId]) return false
      return this.submitCaseAnswer(teamId, this.case.answers[teamId] || '（超时，由主控结束作答）')
    },

    nextCaseTeam() {
      if (!this.case.current) return false
      if (!this.case.submitted[this.case.current]) return false
      if (!this.judgeComplete('case', this.case.current)) return false
      this.case.finished[this.case.current] = true
      const pending = this.case.queue.filter((id) => !this.case.finished[id])
      this.case.complete = pending.length === 0
      this.case.current = null
      this.case.called = false
      this.case.phase = 'idle'
      this.case.judging = false
      this.case.timeUp = false
      this.case.opening = null
      this.case.index = pending.length ? this.case.queue.indexOf(pending[0]) : this.case.queue.length - 1
      return true
    },

    /* ========== 实践检验（与案例同款，3 个盲盒） ========== */
    callPracticeTeam(teamId) {
      if (this.stage.key !== 'practice' || this.practice.judging) return false
      if (this.practice.current) return false
      const team = this.teamById(teamId)
      if (!team || team.out || this.practice.finished[teamId]) return false
      this.practice.index = Math.max(0, this.practice.queue.indexOf(teamId))
      this.practice.current = teamId
      this.practice.called = true
      this.practice.phase = 'idle'
      this.practice.thinkEndsAt = null
      this.practice.answerEndsAt = null
      this.practice.timeUp = false
      this.practice.opening = null
      return true
    },

    drawPracticeBox(teamId, boxIndex = null) {
      if (this.stage.key !== 'practice') return null
      if (this.practice.current !== teamId || !this.practice.called || this.practice.judging) return null
      if (this.practice.draw[teamId] || this.practice.phase !== 'idle') return null
      const used = new Set(Object.values(this.practice.draw))
      let question = null
      if (boxIndex != null) {
        const candidate = PRACTICE_QUESTIONS[boxIndex]
        if (candidate && !used.has(candidate.id)) question = candidate
      } else {
        const pool = PRACTICE_QUESTIONS.filter((q) => !used.has(q.id))
        question = pool[Math.floor(Math.random() * pool.length)]
      }
      if (!question) return null
      this.practice.draw[teamId] = question.id
      this.practice.boxIndex[teamId] = question.boxNo - 1
      this.practice.phase = 'thinking'
      this.practice.thinkEndsAt = this.now + 60 * 1000
      this.practice.answerEndsAt = null
      this.practice.opening = {
        teamId,
        boxIndex: question.boxNo - 1,
        opened: false,
        revealAt: this.now + 1400,
      }
      return question
    },

    startPracticeAnswering(teamId) {
      if (this.practice.current !== teamId || this.practice.phase !== 'thinking') return false
      this.practice.phase = 'answering'
      this.practice.thinkEndsAt = null
      this.practice.answerEndsAt = this.now + 300 * 1000
      this.practice.opening = null
      return true
    },

    usePracticeAssist(teamId) {
      if (this.stage.key !== 'practice' || !this.practice.draw[teamId] || this.practice.assist[teamId] || this.practice.submitted[teamId]) return false
      this.practice.assist[teamId] = true
      return true
    },

    submitPracticeAnswer(teamId) {
      if (this.stage.key !== 'practice') return false
      const team = this.teamById(teamId)
      if (!team || team.out || this.practice.submitted[teamId] || !this.practice.draw[teamId]) return false
      if (this.practice.current !== teamId) return false
      this.practice.answers[teamId] = '（现场口头作答）'
      this.practice.submitted[teamId] = true
      this.practice.phase = 'done'
      this.practice.judging = true
      this.practice.thinkEndsAt = null
      this.practice.answerEndsAt = null
      this.practice.opening = null
      return true
    },

    nextPracticeTeam() {
      if (!this.practice.current) return false
      if (!this.practice.submitted[this.practice.current]) return false
      if (!this.judgeComplete('practice', this.practice.current)) return false
      this.practice.finished[this.practice.current] = true
      const pending = this.practice.queue.filter((id) => !this.practice.finished[id])
      this.practice.complete = pending.length === 0
      this.practice.current = null
      this.practice.called = false
      this.practice.phase = 'idle'
      this.practice.judging = false
      this.practice.timeUp = false
      this.practice.opening = null
      this.practice.index = pending.length ? this.practice.queue.indexOf(pending[0]) : this.practice.queue.length - 1
      return true
    },

    /* ========== 实操组装 ========== */
    pushPracticalTeam(teamId) {
      if (this.stage.key !== 'practical' || this.practical.current) return false
      const team = this.teamById(teamId)
      if (!team || team.out || this.practical.finished[teamId]) return false
      this.practical.index = Math.max(0, this.practical.queue.indexOf(teamId))
      this.practical.current = teamId
      this.practical.startedAt = null
      this.practical.endsAt = null
      this.practical.confirmedAt = null
      this.practical.usedSeconds = null
      this.practical.timeUp = false
      this.practical.judging = false
      return true
    },

    startPracticalAnswer(teamId) {
      if (this.stage.key !== 'practical' || this.practical.current !== teamId) return false
      if (this.practical.startedAt || this.practical.confirmedAt) return false
      this.practical.startedAt = this.now
      this.practical.endsAt = this.now + (this.practical.timeLimit || 180) * 1000
      this.practical.timeUp = false
      return true
    },

    confirmPracticalAnswer(teamId) {
      if (this.stage.key !== 'practical' || this.practical.current !== teamId) return false
      if (!this.practical.startedAt || this.practical.confirmedAt) return false
      this.practical.usedSeconds = Math.min(
        this.practical.timeLimit || 180,
        Math.max(0, Math.round((this.now - this.practical.startedAt) / 1000)),
      )
      this.practical.confirmedAt = this.now
      this.practical.judging = true
      return true
    },

    setPracticalEntry(teamId, field, value) {
      if (field === 'time') this.practical.time[teamId] = value
      if (field === 'result') this.practical.result[teamId] = value
    },

    nextPracticalTeam() {
      if (!this.practical.current) return false
      if (!this.practical.confirmedAt) return false
      if (!this.judgeComplete('practical', this.practical.current)) return false
      this.practical.finished[this.practical.current] = true
      const pending = this.practical.queue.filter((id) => !this.practical.finished[id])
      this.practical.complete = pending.length === 0
      this.practical.current = null
      this.practical.judging = false
      this.practical.startedAt = null
      this.practical.endsAt = null
      this.practical.confirmedAt = null
      this.practical.timeUp = false
      this.practical.index = pending.length ? this.practical.queue.indexOf(pending[0]) : this.practical.queue.length - 1
      return true
    },

    /* ========== 评分 ========== */
    setJudgeScore(stageKey, teamId, judgeId, dims) {
      if (!Array.isArray(dims) || dims.length < 3) return false
      const key = `${stageKey}:${teamId}:${judgeId}`
      if (Array.isArray(this.judgeScores[key])) return false
      const maxes = [40, 35, 25]
      const values = dims.slice(0, 3).map((v, i) => clamp(Math.round(Number(v) || 0), 0, maxes[i]))
      this.judgeScores[key] = values
      return true
    },

    simulateJudges(stageKey, teamId) {
      const team = this.teamById(teamId)
      if (!team) return
      this.judges.forEach((judge, index) => {
        const key = `${stageKey}:${teamId}:${judge.id}`
        if (Array.isArray(this.judgeScores[key])) return
        const maxes = [40, 35, 25]
        const base = [31, 27, 19]
        const jitter = (team.no * 3 + index * 2) % 5
        this.judgeScores[key] = [
          clamp(base[0] + jitter, 0, maxes[0]),
          clamp(base[1] + (jitter % 3), 0, maxes[1]),
          clamp(base[2] + (jitter % 2), 0, maxes[2]),
        ]
      })
    },

    /* ========== 中场互动 ========== */
    importMidgame(payload) {
      if (!payload || typeof payload !== 'object') return false
      const cards = Array.isArray(payload.cards) ? payload.cards : []
      const predictions = Array.isArray(payload.predictions) ? payload.predictions : []
      this.midgame = {
        title: payload.title || 'AI 中场解析',
        summary: payload.summary || '',
        champion: payload.champion || '',
        cards: cards.map((c) => ({
          team: c.team || c.name || '',
          comment: c.comment || c.weakness || '',
          probability: c.probability ?? null,
        })),
        predictions: predictions.map((p) => ({
          team: p.team || p.name || '',
          probability: p.probability ?? p.winRate ?? null,
          weakness: p.weakness || p.weaknessAnalysis || '',
        })),
      }
      return true
    },

    buildMidgameExport() {
      return {
        title: '设备技能 AI 挑战赛 · 中场数据',
        exportedAt: new Date().toISOString(),
        stage: this.stage.name,
        teams: this.activeTeams.map((team) => ({
          team: team.name,
          case: this.caseQuestionFor(team.id)?.title || '',
          answer: this.case.answers[team.id] || '',
          score: this.totalFor(team),
          judges: this.judges.map((judge) => ({
            judge: judge.name,
            dims: this.judgeDims('case', team.id, judge.id),
          })),
        })),
        ranking: this.ranking.map((row) => ({ team: row.team.name, score: row.total })),
      }
    },

    publishAwards(payload) {
      if (payload) {
        this.awards = {
          org: Array.isArray(payload.org) ? payload.org.slice(0, 3) : [],
          model: payload.model || '',
          teacher: payload.teacher || '',
        }
      }
      this.event.published = true
    },

    /* ========== 赛前配置 ========== */
    updateStage(index, patch) {
      const stage = this.stages[index]
      if (!stage) return
      if (patch.duration != null) stage.duration = Math.max(60, Number(patch.duration) || stage.duration)
      if (patch.questionCount != null) stage.questionCount = Math.max(0, Number(patch.questionCount) || 0)
    },

    updateTeam(teamId, patch) {
      const team = this.teamById(teamId)
      if (!team) return
      Object.assign(team, patch)
    },

    updateJudge(judgeId, patch) {
      const judge = this.judgeById(judgeId)
      if (!judge) return
      Object.assign(judge, patch)
    },

    toggleRosterLock() {
      this.rosterLocked = !this.rosterLocked
    },

    buildAnswerExport() {
      return {
        event: this.event.name,
        stage: this.stage.name,
        stageKey: this.stage.key,
        exportedAt: new Date().toISOString(),
        teams: this.teams.map((team) => ({
          team: team.name,
          status: this.teamStatus(team.id),
          total: this.totalFor(team),
          must: this.must.answers[team.id] || null,
          case: {
            question: this.caseQuestionFor(team.id)?.title || '',
            answer: this.case.answers[team.id] || '',
            assist: this.isAssistUsed('case', team.id),
          },
          practice: {
            question: this.practiceQuestionFor(team.id)?.title || '',
            answer: this.practice.answers[team.id] || '',
            assist: this.isAssistUsed('practice', team.id),
          },
          practical: {
            time: this.practical.usedSeconds ?? '',
            result: this.practical.confirmedAt ? '已确认作答' : '',
          },
          judgeScores: this.judges.reduce((acc, judge) => {
            const dims = this.judgeDims('case', team.id, judge.id)
            if (dims) acc[judge.name] = dims
            return acc
          }, {}),
        })),
        ranking: this.ranking.map((row) => ({ rank: row.rank, team: row.team.name, total: row.total })),
      }
    },
  },
})
