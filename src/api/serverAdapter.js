import { apiFetch, post } from './http'
import { toast } from '../ui/toast'
import { CASE_QUESTIONS, MUST_QUESTIONS, PRACTICAL_TASK, PRACTICE_QUESTIONS, RUSH_QUESTIONS } from '../data/mock'

let requestSeq = 0

function replaceArray(target, items) {
  target.splice(0, target.length, ...(items || []))
}

function syncQuestions(questions) {
  if (!questions) return
  replaceArray(MUST_QUESTIONS, questions.must)
  replaceArray(RUSH_QUESTIONS, questions.rush)
  replaceArray(CASE_QUESTIONS, questions.case)
  replaceArray(PRACTICE_QUESTIONS, questions.practice)
  if (questions.practical?.[0]) Object.assign(PRACTICAL_TASK, questions.practical[0])
}

function hydrate(store, snapshot) {
  if (!snapshot || typeof snapshot !== 'object') return
  // HTTP 动作响应可能晚于 WebSocket 快照到达；旧 rev 不能覆盖新状态
  const incomingRev = Number(snapshot.rev)
  const currentRev = Number(store.rev)
  if (Number.isFinite(incomingRev) && Number.isFinite(currentRev) && incomingRev < currentRev) return
  syncQuestions(snapshot.questions)
  const { serverNow, ...rest } = snapshot
  if (serverNow) store.serverOffset = serverNow - Date.now()
  store.$patch({ ...rest, now: serverNow || Date.now() })
}

export function installServerAdapter(store) {
  const notify = (error) => toast(error?.message || '服务端操作失败', 'error')

  const run = (path, body, onSuccess) => {
    post(path, body)
      .then((snapshot) => {
        hydrate(store, snapshot)
        onSuccess?.(snapshot)
      })
      .catch(notify)
    return true
  }

  const runBody = (path, body) => run(path, body || {})
  const host = (path, body) => runBody(`/host${path}`, body)
  const team = (path, body) => runBody(`/team${path}`, body)

  store.hydrateSnapshot = (snapshot) => hydrate(store, snapshot)
  store.startEvent = () => host('/start')
  store.resetEvent = () => post('/host/reset')
    .then((snapshot) => { hydrate(store, snapshot); return true })
    .catch((error) => { notify(error); return false })
  store.advanceStage = () => host('/advance')
  store.enterStage = (index) => host('/stage/enter', { index })
  store.pauseTimer = () => host('/timer/pause')
  store.resumeTimer = () => host('/timer/resume')
  store.resetTimer = () => host('/timer/reset')
  store.simulateMustSubmissions = () => host('/must/simulate')
  store.submitMust = (teamId, answers) => team('/must/submit', { answers: answers || {} })
  store.pushRush = () => host('/rush/push')
  store.buzzRush = () => team('/rush/buzz', { requestId: `req-${Date.now()}-${++requestSeq}` })
  store.revealRush = () => host('/rush/reveal')
  store.confirmRush = (ok) => host('/rush/confirm', { result: ok ? 'correct' : 'wrong' })
  store.skipRush = () => host('/rush/skip')
  store.callCaseTeam = (teamId) => host('/case/call', { teamId })
  store.callNextCaseTeam = () => true
  store.drawCaseBox = (teamId, boxIndex) => {
    team('/case/draw', { boxNo: boxIndex ?? null })
    return { id: 'pending' }
  }
  store.startCaseAnswering = () => team('/case/start')
  store.useCaseAssist = () => team('/case/assist')
  store.submitCaseAnswer = () => team('/case/confirm')
  store.forceSubmitCase = () => host('/case/force-submit')
  store.nextCaseTeam = () => host('/case/next')
  store.simulateCaseRemaining = () => host('/case/simulate')
  store.callPracticeTeam = (teamId) => host('/practice/call', { teamId })
  store.drawPracticeBox = (teamId, boxIndex) => {
    team('/practice/draw', { boxNo: boxIndex ?? null })
    return { id: 'pending' }
  }
  store.startPracticeAnswering = () => team('/practice/start')
  store.usePracticeAssist = () => team('/practice/assist')
  store.submitPracticeAnswer = () => team('/practice/confirm')
  store.nextPracticeTeam = () => host('/practice/next')
  store.simulatePracticeRemaining = () => host('/practice/simulate')
  store.pushPracticalTeam = (teamId) => host('/practical/push', { teamId })
  store.startPracticalAnswer = () => team('/practical/start')
  store.confirmPracticalAnswer = () => team('/practical/confirm')
  store.nextPracticalTeam = () => host('/practical/next')
  store.simulatePracticalRemaining = () => host('/practical/simulate')
  store.setJudgeScore = (stageKey, teamId, judgeId, dims) => {
    return post('/judge/score', { stageId: stageKey, teamId, dims })
      .then((snapshot) => { hydrate(store, snapshot); return true })
      .catch(notify)
  }
  store.simulateJudges = (stageKey, teamId) => host(`/${stageKey}/simulate-judges`, { teamId })
  store.settleStage = () => host('/settle')
  store.revealSettlement = () => host('/settlement/reveal')
  store.skipSettlement = () => host('/settlement/push')
  store.publishAwards = (awards) => host('/awards', awards || {})
  store.toggleRosterLock = () => {
    post('/setup/roster-lock', { locked: !store.rosterLocked })
      .then((snapshot) => hydrate(store, snapshot))
      .catch(notify)
    return true
  }
  store.updateTeam = (teamId, patch) => {
    apiFetch(`/setup/teams/${teamId}`, { method: 'PUT', body: JSON.stringify(patch) }).catch(notify)
    return true
  }
  store.updateJudge = (judgeId, patch) => {
    apiFetch(`/setup/judges/${judgeId}`, { method: 'PUT', body: JSON.stringify({ name: patch.name }) }).catch(notify)
    return true
  }
  store.updateStage = (index, patch) => {
    const stage = store.stages[index]
    if (!stage) return false
    const body = {}
    if (patch.duration != null) body.duration = patch.duration
    if (patch.questionCount != null) body.questionCount = patch.questionCount
    apiFetch(`/setup/stages/${stage.key}`, { method: 'PUT', body: JSON.stringify(body) }).catch(notify)
    return true
  }
  store.importMidgame = (data) => host('/midgame/import', data || {})
}
