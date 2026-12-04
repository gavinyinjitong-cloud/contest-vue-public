<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  BookOpen,
  CalendarClock,
  Check,
  CircleHelp,
  Database,
  FileJson,
  Inbox,
  Lock,
  Pencil,
  Play,
  Plus,
  RefreshCw,
  Save,
  ShieldCheck,
  Sparkles,
  Trash2,
  Unlock,
  Users,
  Wand2,
  X,
} from '@lucide/vue'
import AppShell from '../components/AppShell.vue'
import { useCompetitionStore } from '../stores/competition'
import { API_MODE } from '../stores/auth'
import { apiFetch, post } from '../api/http'
import { bankOf } from '../data/mock'
import { toast } from '../ui/toast'

const store = useCompetitionStore()
const router = useRouter()

const tab = ref(store.setupTab || 'teams')
const bankText = ref('')
const bankType = ref('all')
const bankCategory = ref('all')
const selectedBank = ref([])

function typeOf(item) {
  if (item.type) return item.type
  if (item.pool === 'case') return 'case'
  if (item.pool === 'practice') return 'practice'
  if (item.pool === 'practical') return 'practical'
  return 'choice'
}

const bankItems = reactive(
  bankOf().map((q) => ({
    ...q,
    type: typeOf(q),
    reviewed: true,
    locked: true,
  })),
)
const pendingItems = ref([])

const categories = computed(() => [...new Set(bankItems.map((q) => q.category).filter(Boolean))])
const bankTypeOptions = [
  ['all', '全部题型'],
  ['choice', '选择题'],
  ['judge', '判断题'],
  ['short', '简答题'],
  ['case', '案例题'],
  ['practice', '实践检验题'],
  ['practical', '实操题'],
]

const filteredBank = computed(() => {
  const keyword = bankText.value.trim().toLowerCase()
  return bankItems.filter((q) => {
    if (!q.reviewed) return false
    if (bankType.value !== 'all' && q.type !== bankType.value) return false
    if (bankCategory.value !== 'all' && q.category !== bankCategory.value) return false
    if (!keyword) return true
    return String(q.title || '').toLowerCase().includes(keyword) || String(q.category || '').toLowerCase().includes(keyword)
  })
})

const allSelected = computed(() => filteredBank.value.length > 0 && filteredBank.value.every((q) => selectedBank.value.includes(q.id)))
const totalQuestions = computed(() => bankItems.length)

const stageMinutes = (stage) => Math.round(stage.duration / 60)
const liveQuestions = computed(() => store.stages.reduce((sum, stage) => sum + (stage.key === 'break' ? 0 : stage.questionCount), 0))

function setTab(next) {
  tab.value = next
  store.setupTab = next
}

function startEvent() {
  if (store.event.started) {
    router.push('/admin/control')
    return
  }
  store.startEvent()
  toast('比赛已开始，进入第一环节', 'success')
  router.push('/admin/control')
}

function lockRoster() {
  store.toggleRosterLock()
  toast(store.rosterLocked ? '配置已锁定' : '已解锁，可继续编辑', store.rosterLocked ? 'success' : 'info')
}

function updateDuration(stage, index, event) {
  const minutes = Math.max(1, Number(event.target.value) || 1)
  store.updateStage(index, { duration: minutes * 60 })
  toast(`${stage.short}时长已更新为 ${minutes} 分钟`, 'success')
}

function updateCount(stage, index, event) {
  const count = Math.max(0, Number(event.target.value) || 0)
  store.updateStage(index, { questionCount: count })
  if (Array.isArray(schedule[stage.key]) && schedule[stage.key].length > count) {
    schedule[stage.key] = schedule[stage.key].slice(0, count)
  }
}

/* ===== 题库配置 ===== */
function toggleSelect(id) {
  const index = selectedBank.value.indexOf(id)
  if (index >= 0) selectedBank.value.splice(index, 1)
  else selectedBank.value.push(id)
}

function toggleAll() {
  if (allSelected.value) selectedBank.value = []
  else selectedBank.value = filteredBank.value.map((q) => q.id)
}

function setLocked(locked) {
  if (!selectedBank.value.length) {
    toast('请先选择题目', 'error')
    return
  }
  bankItems.forEach((q) => {
    if (selectedBank.value.includes(q.id)) q.locked = locked
  })
  if (API_MODE) post('/setup/questions/lock', { ids: [...selectedBank.value], locked }).catch(() => {})
  toast(locked ? `已锁定 ${selectedBank.value.length} 题` : `已取消锁定 ${selectedBank.value.length} 题`, 'success')
}

function toggleLock(item) {
  item.locked = !item.locked
  if (API_MODE) post('/setup/questions/lock', { ids: [item.id], locked: item.locked }).catch(() => {})
}

function deleteBank(item) {
  if (!window.confirm(`确定删除「${item.title}」？`)) return
  const index = bankItems.findIndex((q) => q.id === item.id)
  if (index >= 0) bankItems.splice(index, 1)
  selectedBank.value = selectedBank.value.filter((id) => id !== item.id)
  Object.keys(schedule).forEach((key) => {
    schedule[key] = schedule[key].filter((id) => id !== item.id)
  })
  if (API_MODE) apiFetch(`/setup/questions/${item.id}`, { method: 'DELETE' }).catch(() => {})
  toast('题目已删除', 'info')
}

const editorOpen = ref(false)
const editorId = ref('')
const editorForm = reactive({
  title: '',
  type: 'choice',
  category: '',
  options: { A: '', B: '', C: '', D: '' },
  text: '',
  answer: '',
  explain: '',
  aiAnswer: '',
  answerPoints: '',
  assistHint: '',
})

function openEditor(item = null) {
  editorId.value = item?.id || ''
  editorForm.title = item?.title || ''
  editorForm.type = item?.type || 'choice'
  editorForm.category = item?.category || ''
  editorForm.options = {
    A: item?.options?.A || '',
    B: item?.options?.B || '',
    C: item?.options?.C || '',
    D: item?.options?.D || '',
  }
  editorForm.text = item?.text || ''
  editorForm.answer = item?.answer || ''
  editorForm.explain = item?.explain || ''
  editorForm.aiAnswer = item?.aiAnswer || ''
  editorForm.answerPoints = Array.isArray(item?.answerPoints) ? item.answerPoints.join('、') : (item?.answerPoints || '')
  editorForm.assistHint = item?.assistHint || ''
  editorOpen.value = true
}

function closeEditor() {
  editorOpen.value = false
}

function saveEditor() {
  const title = editorForm.title.trim()
  if (!title) {
    toast('请填写题干', 'error')
    return
  }
  const type = editorForm.type
  const subjective = ['short', 'case', 'practice', 'practical'].includes(type)
  if (type === 'choice') {
    if (!['A', 'B', 'C', 'D'].every((k) => String(editorForm.options[k] || '').trim())) {
      toast('选择题需要填写 A–D 四个选项', 'error')
      return
    }
    if (!['A', 'B', 'C', 'D'].includes(editorForm.answer)) {
      toast('请选择正确选项 A–D', 'error')
      return
    }
  }
  if (type === 'judge' && !['A', 'B'].includes(editorForm.answer)) {
    toast('请选择判断题答案：正确/错误', 'error')
    return
  }
  const typeLabel = bankTypeOptions.find(([value]) => value === type)?.[1] || '选择题'
  const options = type === 'choice'
    ? { ...editorForm.options }
    : type === 'judge'
      ? { A: '正确', B: '错误' }
      : {}
  const data = {
    title,
    type,
    typeLabel,
    category: editorForm.category.trim() || '未分类',
    options,
    text: subjective ? editorForm.text.trim() : '',
    answer: editorForm.answer.trim(),
    explain: subjective ? '' : editorForm.explain.trim(),
    aiAnswer: subjective ? editorForm.aiAnswer.trim() : '',
    answerPoints: subjective
      ? editorForm.answerPoints.split(/[、,，]/).map((s) => s.trim()).filter(Boolean)
      : [],
    assistHint: subjective ? editorForm.assistHint.trim() : '',
    pool: type === 'choice' || type === 'judge' || type === 'short' ? 'must' : type,
    reviewed: true,
    locked: true,
  }
  const targetId = editorId.value || `custom-${Date.now()}`
  if (editorId.value) {
    const item = bankItems.find((q) => q.id === editorId.value)
    if (item) Object.assign(item, data)
    toast('题目已更新', 'success')
  } else {
    bankItems.push({ id: targetId, ...data })
    toast('题目已新增', 'success')
  }
  if (API_MODE) {
    const body = {
      id: targetId, title, type, category: data.category,
      options: data.options, answer: data.answer, explain: data.explain,
      aiAnswer: data.aiAnswer, answerPoints: data.answerPoints, assistHint: data.assistHint,
      boxNo: null, text: data.text,
    }
    const request = editorId.value
      ? apiFetch(`/setup/questions/${editorId.value}`, { method: 'PUT', body: JSON.stringify(body) })
      : post('/setup/questions', body)
    request.catch((error) => toast(error.message || '题目保存失败', 'error'))
  }
  editorOpen.value = false
}

function selectMaterial() {
  const samples = [
    { id: `pending-${Date.now()}-1`, type: 'choice', typeLabel: '选择题', pool: 'must', title: '泵启动前应确认泵体充满介质。', category: '设备基础', answer: 'A' },
    { id: `pending-${Date.now()}-2`, type: 'short', typeLabel: '简答题', pool: 'must', title: '简述密封冲洗压力的检查要点。', category: '密封系统', answerPoints: ['压力', '流量', '泄漏'] },
  ]
  const existing = new Set(pendingItems.value.map((q) => q.title))
  const next = samples.filter((q) => !existing.has(q.title))
  pendingItems.value.push(...next)
  toast(next.length ? `已加入 ${next.length} 道待审核题目` : '待审核列表已有示例题目', 'info')
}

function approvePending(item) {
  pendingItems.value = pendingItems.value.filter((q) => q.id !== item.id)
  bankItems.push({ ...item, id: `bank-${Date.now()}`, reviewed: true, locked: true })
  toast('审核通过，已入库', 'success')
}

function deletePending(item) {
  pendingItems.value = pendingItems.value.filter((q) => q.id !== item.id)
}

/* ===== 赛程配置 ===== */
const scheduleRound = ref(0)
const schedule = reactive({})
store.stages.forEach((stage) => {
  schedule[stage.key] = []
})

async function loadSetupData() {
  if (!API_MODE) return
  try {
    const data = await apiFetch('/setup')
    bankItems.splice(0, bankItems.length, ...(data.questions || []))
    Object.keys(schedule).forEach((key) => delete schedule[key])
    const saved = data.schedule || {}
    const hasSaved = Object.values(saved).some((ids) => Array.isArray(ids) && ids.length)
    if (hasSaved) {
      Object.assign(schedule, saved)
    } else {
      // 题库已按 active pool 配好时，赛程页默认同步显示当前题池
      Object.assign(schedule, activeScheduleFromBank())
    }
    if (data.rosterLocked != null) store.rosterLocked = data.rosterLocked
  } catch (error) {
    console.warn('[setup] 配置加载失败', error)
  }
}

onMounted(loadSetupData)

const importInput = ref(null)

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

async function exportBank() {
  if (API_MODE) {
    const data = await apiFetch('/setup/questions/export')
    downloadJson(`contest-questions-${new Date().toISOString().slice(0, 10)}.json`, data)
  } else {
    downloadJson('contest-questions.json', { questions: bankItems })
  }
  toast('题库已导出 JSON', 'success')
}

function chooseImport() {
  importInput.value?.click()
}

async function importBankFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  try {
    const parsed = JSON.parse(await file.text())
    const questions = Array.isArray(parsed) ? parsed : parsed.questions || []
    if (API_MODE) {
      const result = await post('/setup/questions/import', { questions })
      await loadSetupData()
      toast(`导入完成：新增 ${result.imported} 题，跳过 ${result.skipped} 题`, 'success')
    } else {
      bankItems.push(...questions.map((q) => ({ locked: true, ...q })))
      toast(`本地导入 ${questions.length} 题`, 'success')
    }
  } catch (error) {
    toast(error.message || '题库文件解析失败', 'error')
  }
}

const currentStage = computed(() => store.stages[scheduleRound.value])
const assigned = computed(() => (currentStage.value ? schedule[currentStage.value.key] || [] : []))
const assignedItems = computed(() => assigned.value.map((id) => bankItems.find((q) => q.id === id)).filter(Boolean))
const stageTypeMap = {
  must: ['choice', 'judge', 'short'],
  rush1: ['choice'],
  rush2: ['choice'],
  case: ['case'],
  practice: ['practice'],
  practical: ['practical'],
  break: [],
}
const configurableCount = computed(() => store.stages.filter((stage) => stage.key !== 'break').length)
const configuredCount = computed(
  () => store.stages.filter((stage) => stage.key !== 'break' && (schedule[stage.key] || []).length >= stage.questionCount).length,
)
const usedElsewhere = computed(() => {
  const set = new Set()
  Object.entries(schedule).forEach(([key, ids]) => {
    if (key !== currentStage.value?.key) ids.forEach((id) => set.add(id))
  })
  return set
})
const candidatePool = computed(() => {
  const allowed = stageTypeMap[currentStage.value?.key] || []
  return bankItems.filter(
    (q) =>
      q.reviewed &&
      q.locked &&
      allowed.includes(q.type) &&
      !usedElsewhere.value.has(q.id) &&
      !assigned.value.includes(q.id),
  )
})

function assignedCountFor(stage) {
  return schedule[stage.key]?.length || 0
}

function activeScheduleFromBank() {
  const result = {}
  store.stages.forEach((stage) => {
    const limit = stage.kind === 'rush' ? undefined : stage.questionCount
    result[stage.key] = bankItems
      .filter((q) => q.pool === stage.key && q.locked)
      .sort((a, b) => (a.boxNo ?? 999) - (b.boxNo ?? 999))
      .slice(0, limit)
      .map((q) => q.id)
  })
  return result
}

function syncScheduleFromBank() {
  Object.assign(schedule, activeScheduleFromBank())
  toast('已按题库 active 题池同步赛程，请点击保存配置', 'success')
}

function autoAssign() {
  if (!currentStage.value || currentStage.value.key === 'break') return
  const need = Math.max(0, currentStage.value.questionCount - assigned.value.length)
  const picks = candidatePool.value.slice(0, need).map((q) => q.id)
  schedule[currentStage.value.key] = [...assigned.value, ...picks]
  toast(`已分配 ${picks.length} 题，当前 ${schedule[currentStage.value.key].length} / ${currentStage.value.questionCount}`, 'success')
}

function addAssigned(item) {
  if (!currentStage.value || assigned.value.length >= currentStage.value.questionCount) return
  schedule[currentStage.value.key] = [...assigned.value, item.id]
}

function removeAssigned(id) {
  if (!currentStage.value) return
  schedule[currentStage.value.key] = assigned.value.filter((item) => item !== id)
}

function clearAssigned() {
  if (!currentStage.value) return
  schedule[currentStage.value.key] = []
}

async function saveSchedule() {
  const stage = currentStage.value
  if (!stage) return
  if (stage.key !== 'break' && assigned.value.length < stage.questionCount) {
    toast(`还差 ${stage.questionCount - assigned.value.length} 题未分配`, 'error')
    return
  }
  if (API_MODE) {
    try {
      await apiFetch('/setup/schedule', {
        method: 'PUT',
        body: JSON.stringify({ schedule: JSON.parse(JSON.stringify(schedule)) }),
      })
      await loadSetupData()
      toast(`${stage.short}赛程已保存并应用`, 'success')
    } catch (error) {
      toast(error.message || '赛程保存失败', 'error')
    }
    return
  }
  toast(`${stage.short}赛程已保存`, 'success')
}
</script>

<template>
  <AppShell active="setup">
    <div class="page-head">
      <div>
        <h1 class="page-title">赛事准备</h1>
        <p class="page-sub">配置队伍与权限、题库与赛程，确认后开始比赛。</p>
      </div>
      <div class="row">
        <span class="tag" :class="store.event.started ? 'is-ok' : 'is-info'">
          {{ store.event.started ? '比赛已开始' : '赛前配置中' }}
        </span>
        <button type="button" class="btn btn-primary" @click="startEvent">
          <Play class="icon" />
          {{ store.event.started ? '进入赛事总控' : '开始比赛' }}
        </button>
      </div>
    </div>

    <div class="hero">
      <div class="hero-main">
        <span class="hero-kicker">DEVICE SKILL · AI CHALLENGE</span>
        <h2>四时有序 · 成长有节</h2>
        <p>8 支队伍 · 5 名裁判 · 7 个环节 · {{ API_MODE ? 'B/S 实时服务端演练' : '全流程本地 mock 演练' }}</p>
      </div>
      <div class="hero-stats">
        <div>
          <b class="num">8</b>
          <span>参赛队伍</span>
        </div>
        <div>
          <b class="num">5</b>
          <span>裁判</span>
        </div>
        <div>
          <b class="num">7</b>
          <span>比赛环节</span>
        </div>
        <div>
          <b class="num">{{ liveQuestions }}</b>
          <span>本轮题目</span>
        </div>
      </div>
    </div>

    <div class="tabs" role="tablist" aria-label="赛事准备">
      <button type="button" role="tab" :aria-selected="tab === 'teams'" class="tab" :class="{ 'is-active': tab === 'teams' }" @click="setTab('teams')">
        <Users class="icon" />队伍与权限
      </button>
      <button type="button" role="tab" :aria-selected="tab === 'bank'" class="tab" :class="{ 'is-active': tab === 'bank' }" @click="setTab('bank')">
        <Database class="icon" />题库配置
      </button>
      <button type="button" role="tab" :aria-selected="tab === 'schedule'" class="tab" :class="{ 'is-active': tab === 'schedule' }" @click="setTab('schedule')">
        <CalendarClock class="icon" />赛程配置
      </button>
    </div>

    <!-- 队伍与权限：沿用原型 V4 的「职位 / 对应参赛人 / 可见页面」表格 -->
    <div v-if="tab === 'teams'" class="stack">
      <section class="panel">
        <div class="panel-head">
          <div class="row">
            <Users class="head-icon" />
            <h2>队伍与权限</h2>
            <span class="subtle">{{ store.teams.length }} 支队伍 · 5 名裁判</span>
          </div>
          <div class="row">
            <button type="button" class="btn btn-sm" @click="lockRoster">
              <component :is="store.rosterLocked ? Unlock : Lock" class="icon" />
              {{ store.rosterLocked ? '取消确定' : '确定配置' }}
            </button>
            <button type="button" class="btn btn-primary btn-sm" disabled title="当前赛制固定 8 支队伍">
              <Plus class="icon" />新增队伍
            </button>
          </div>
        </div>
        <div class="table-wrap">
          <table class="table teams-table">
            <thead>
              <tr>
                <th class="position-cell">职位</th>
                <th>对应参赛人</th>
                <th class="page-cell">可见页面</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="tag is-ok">主控</span> 主持人</td>
                <td>
                  <input class="input input-sm person-input" value="刘成杰" readonly aria-label="主控" />
                  <small class="subtle">host · 赛事准备 / 赛事总控</small>
                </td>
                <td class="subtle">赛事准备 / 赛事总控</td>
              </tr>
              <tr>
                <td><span class="tag">大屏</span> 展示终端</td>
                <td>
                  <input class="input input-sm person-input" value="刘成杰" readonly aria-label="大屏" />
                  <small class="subtle">screen · 免登录只读</small>
                </td>
                <td class="subtle">现场大屏</td>
              </tr>
              <tr v-for="judge in store.judges" :key="judge.id">
                <td><span class="tag">裁判</span> {{ judge.no }}</td>
                <td>
                  <input
                    class="input input-sm person-input"
                    :value="judge.name"
                    :disabled="store.rosterLocked"
                    :aria-label="`${judge.no}姓名`"
                    @change="store.updateJudge(judge.id, { name: $event.target.value })"
                  />
                  <small class="subtle">{{ judge.account }} · {{ judge.org }}</small>
                </td>
                <td class="subtle">裁判端</td>
              </tr>
              <tr v-for="team in store.teams" :key="team.id">
                <td><span class="tag">队伍</span> {{ team.name }}</td>
                <td>
                  <input
                    class="input input-sm person-input"
                    :value="team.captain"
                    :disabled="store.rosterLocked"
                    :aria-label="`${team.name}队长`"
                    @change="store.updateTeam(team.id, { captain: $event.target.value })"
                  />
                  <small class="subtle">{{ team.id }} · {{ team.unit }}</small>
                </td>
                <td class="subtle">我的任务</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="panel-body teams-note">
          <p class="subtle">每队 1 个队长账号，4 名队员共用 1 台平板；裁判 5 人分别登录裁判端；大屏免登录只读。</p>
        </div>
      </section>
    </div>

    <!-- 题库配置 -->
    <div v-if="tab === 'bank'" class="bank-layout">
      <section class="panel">
        <div class="panel-head">
          <div class="row"><Inbox class="head-icon" /><h2>待审核</h2></div>
          <span class="subtle">{{ pendingItems.length }} 题待审核</span>
        </div>
        <div class="panel-body">
          <div class="upload-row">
            <button type="button" class="btn btn-primary btn-sm" @click="selectMaterial">
              <Plus class="icon" />选择资料
            </button>
          </div>
          <p class="subtle bank-tip">从资料中提取题目，审核后入库。</p>
          <div class="pending-list">
            <div v-for="item in pendingItems" :key="item.id" class="pending-row">
              <div class="pending-main">
                <strong>{{ item.title }}</strong>
                <small>{{ item.typeLabel }} · {{ item.category }}</small>
              </div>
              <div class="pending-actions">
                <button type="button" class="link-button" @click="approvePending(item)">审核通过</button>
                <button type="button" class="link-button" @click="deletePending(item)">删除</button>
              </div>
            </div>
            <div v-if="!pendingItems.length" class="empty-hint">
              <Inbox class="icon" />
              <span>暂无待审核题目</span>
            </div>
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div class="row"><Database class="head-icon" /><h2>题库</h2><span class="tag">{{ totalQuestions }} 题</span></div>
          <div class="row">
            <input ref="importInput" type="file" accept="application/json,.json" class="visually-hidden" @change="importBankFile" />
            <button type="button" class="btn btn-sm" @click="chooseImport">
              <FileJson class="icon" />导入 JSON
            </button>
            <button type="button" class="btn btn-sm" @click="exportBank">
              <FileJson class="icon" />导出 JSON
            </button>
            <button type="button" class="btn btn-primary btn-sm" @click="openEditor()">
              <Plus class="icon" />新增题目
            </button>
          </div>
        </div>
        <div class="bank-tools">
          <select v-model="bankType" class="select input-sm" aria-label="按题型筛选">
            <option v-for="[value, label] in bankTypeOptions" :key="value" :value="value">{{ label }}</option>
          </select>
          <select v-model="bankCategory" class="select input-sm" aria-label="按专业筛选">
            <option value="all">全部专业</option>
            <option v-for="category in categories" :key="category" :value="category">{{ category }}</option>
          </select>
          <input v-model="bankText" class="input input-sm bank-search" placeholder="搜索题干 / 分类" aria-label="搜索题库" />
          <span class="subtle">已选 {{ selectedBank.length }} 题</span>
          <button type="button" class="btn btn-sm" @click="setLocked(true)">
            <Lock class="icon" />锁定所选
          </button>
          <button type="button" class="btn btn-sm" @click="setLocked(false)">
            <Unlock class="icon" />取消锁定
          </button>
        </div>
        <div class="table-wrap bank-table">
          <table class="table">
            <thead>
              <tr>
                <th class="check-cell"><input type="checkbox" class="row-check" :checked="allSelected" aria-label="全选题库" @change="toggleAll" /></th>
                <th>题型</th>
                <th>分类</th>
                <th>题干</th>
                <th>状态</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in filteredBank" :key="item.id" :class="{ 'is-selected': selectedBank.includes(item.id) }">
                <td class="check-cell"><input type="checkbox" class="row-check" :checked="selectedBank.includes(item.id)" :aria-label="`选择${item.title}`" @change="toggleSelect(item.id)" /></td>
                <td><span class="tag">{{ item.typeLabel }}</span></td>
                <td>{{ item.category }}</td>
                <td class="bank-title">{{ item.title }}</td>
                <td><span class="tag" :class="item.locked ? 'is-ok' : 'is-warn'">{{ item.locked ? '已锁定' : '未锁定' }}</span></td>
                <td>
                  <button type="button" class="link-button" @click="toggleLock(item)">{{ item.locked ? '解锁' : '锁定' }}</button>
                  <button type="button" class="link-button" @click="openEditor(item)">编辑</button>
                  <button type="button" class="link-button danger" @click="deleteBank(item)">删除</button>
                </td>
              </tr>
              <tr v-if="!filteredBank.length">
                <td colspan="6" class="empty-cell">没有匹配的题目</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="panel-foot row-between">
          <span class="subtle">共 {{ filteredBank.length }} 题 · 题库与赛程已落库，支持在线编辑</span>
          <span class="tag is-info">只读预览</span>
        </div>
      </section>
    </div>

    <!-- 赛程配置 -->
    <div v-if="tab === 'schedule'" class="stack schedule-page">
      <section class="panel">
        <div class="panel-head">
          <div class="row"><CalendarClock class="head-icon" /><h2>赛程结构</h2></div>
          <span class="subtle">{{ configuredCount }} / {{ configurableCount }} 环节已配齐</span>
        </div>
        <div class="panel-body">
          <div class="schedule-rounds">
            <button
              v-for="(stage, index) in store.stages"
              :key="stage.key"
              type="button"
              class="schedule-round"
              :class="{ 'is-active': index === scheduleRound }"
              @click="scheduleRound = index"
            >
              <span>{{ stage.short }}</span>
              <small v-if="stage.kind === 'rush' && assignedCountFor(stage) > stage.questionCount">{{ assignedCountFor(stage) }} 题（正式 {{ stage.questionCount }}，含备用）</small>
              <small v-else>{{ assignedCountFor(stage) }} / {{ stage.questionCount }} 题</small>
            </button>
          </div>
        </div>
      </section>

      <div v-if="currentStage" class="schedule-main">
        <section class="panel">
          <div class="panel-head">
            <div>
              <h2>{{ currentStage.name }}</h2>
              <span class="subtle">已分配 {{ assigned.length }} / 需 {{ currentStage.questionCount }} 题</span>
            </div>
            <div class="row">
              <button type="button" class="btn btn-sm" :disabled="currentStage.key === 'break'" @click="syncScheduleFromBank">
                <RefreshCw class="icon" />从题库同步
              </button>
              <button type="button" class="btn btn-sm" :disabled="currentStage.key === 'break'" @click="autoAssign">
                <Wand2 class="icon" />一键分配
              </button>
              <button type="button" class="btn btn-primary btn-sm" @click="saveSchedule">
                <Save class="icon" />保存配置
              </button>
            </div>
          </div>
          <div class="panel-body schedule-body">
            <div class="schedule-tools">
              <label class="field">
                <span class="field-label">时长（分钟）</span>
                <input class="input input-sm num" type="number" min="1" :value="stageMinutes(currentStage)" :disabled="store.event.started" @change="updateDuration(currentStage, scheduleRound, $event)" />
              </label>
              <label class="field">
                <span class="field-label">题量</span>
                <input class="input input-sm num" type="number" min="0" :value="currentStage.questionCount" :disabled="store.event.started || currentStage.key === 'break'" @change="updateCount(currentStage, scheduleRound, $event)" />
              </label>
              <span class="tag">{{ assigned.length }} / {{ currentStage.questionCount }}</span>
              <button type="button" class="btn btn-sm" :disabled="currentStage.key === 'break'" @click="clearAssigned">清空已分配</button>
            </div>
            <p class="subtle">已选题目</p>
            <div class="schedule-assigned">
              <div v-for="item in assignedItems" :key="item.id" class="assigned-row">
                <div>
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.typeLabel }} · {{ item.category }}</small>
                </div>
                <button type="button" class="link-button" @click="removeAssigned(item.id)">移除</button>
              </div>
              <div v-if="!assignedItems.length" class="empty-hint">
                <span>{{ currentStage.key === 'break' ? '中场休息无需配置题目' : '尚未分配题目' }}</span>
              </div>
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-head">
            <div class="row"><BookOpen class="head-icon" /><h2>可选题库</h2></div>
            <span class="subtle">已锁定、未使用</span>
          </div>
          <div class="panel-body schedule-body">
            <div class="schedule-pool">
              <div v-for="item in candidatePool" :key="item.id" class="pool-row">
                <div>
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.typeLabel }} · {{ item.category }}</small>
                </div>
                <button type="button" class="btn btn-sm" :disabled="assigned.length >= currentStage.questionCount" @click="addAssigned(item)">选择</button>
              </div>
              <div v-if="!candidatePool.length" class="empty-hint">
                <span>{{ currentStage.key === 'break' ? '中场休息无需配置题目' : '没有可选题' }}</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- 题目编辑 -->
    <div v-if="editorOpen" class="modal-backdrop" @click.self="closeEditor">
      <div class="modal-card">
        <div class="modal-head">
          <div class="row"><Pencil class="head-icon" /><h2>{{ editorId ? '编辑题目' : '新增题目' }}</h2></div>
          <button type="button" class="icon-button" aria-label="关闭" @click="closeEditor"><X class="icon" /></button>
        </div>
        <div class="modal-body">
          <label class="field">
            <span class="field-label">题干 / 标题</span>
            <textarea v-model="editorForm.title" class="textarea" rows="2" placeholder="选择题/判断题填题干；案例/实践填案例标题" />
          </label>
          <div class="grid grid-2">
            <label class="field">
              <span class="field-label">题型</span>
              <select v-model="editorForm.type" class="select">
                <option v-for="[value, label] in bankTypeOptions.filter(([value]) => value !== 'all')" :key="value" :value="value">{{ label }}</option>
              </select>
            </label>
            <label class="field">
              <span class="field-label">课程 / 分类</span>
              <input v-model="editorForm.category" class="input" placeholder="如：蒸汽疏水阀" />
            </label>
          </div>

          <template v-if="editorForm.type === 'choice'">
            <div class="field">
              <span class="field-label">选项 A–D</span>
              <div class="grid grid-2" style="margin-top: 6px">
                <label v-for="key in ['A', 'B', 'C', 'D']" :key="key" class="field">
                  <span class="field-label">{{ key }}</span>
                  <input v-model="editorForm.options[key]" class="input" :placeholder="`选项 ${key}`" />
                </label>
              </div>
            </div>
            <label class="field">
              <span class="field-label">正确答案</span>
              <select v-model="editorForm.answer" class="select">
                <option value="A">A</option>
                <option value="B">B</option>
                <option value="C">C</option>
                <option value="D">D</option>
              </select>
            </label>
            <label class="field">
              <span class="field-label">解析</span>
              <textarea v-model="editorForm.explain" class="textarea" rows="2" placeholder="答案说明（可选）" />
            </label>
          </template>

          <template v-else-if="editorForm.type === 'judge'">
            <label class="field">
              <span class="field-label">正确答案</span>
              <select v-model="editorForm.answer" class="select">
                <option value="A">正确</option>
                <option value="B">错误</option>
              </select>
            </label>
            <label class="field">
              <span class="field-label">解析</span>
              <textarea v-model="editorForm.explain" class="textarea" rows="2" placeholder="答案说明（可选）" />
            </label>
          </template>

          <template v-else>
            <label class="field">
              <span class="field-label">案例 / 任务描述</span>
              <textarea v-model="editorForm.text" class="textarea" rows="4" placeholder="案例背景、现场任务或实践场景" />
            </label>
            <label class="field">
              <span class="field-label">参考答案</span>
              <textarea v-model="editorForm.answer" class="textarea" rows="4" placeholder="只对裁判/主控展示，选手和大屏不可见" />
            </label>
            <label class="field">
              <span class="field-label">AI 参考答案</span>
              <textarea v-model="editorForm.aiAnswer" class="textarea" rows="2" placeholder="AI 参考答案（可选）" />
            </label>
            <label class="field">
              <span class="field-label">评分要点（顿号分隔）</span>
              <input v-model="editorForm.answerPoints" class="input" placeholder="如：故障判断、处置流程、专业表述" />
            </label>
            <label class="field">
              <span class="field-label">AI 辅助提示</span>
              <input v-model="editorForm.assistHint" class="input" placeholder="选手点击 AI 辅助时显示的提示（可选）" />
            </label>
          </template>
        </div>
        <div class="modal-foot">
          <button type="button" class="btn" @click="closeEditor">取消</button>
          <button type="button" class="btn btn-primary" @click="saveEditor"><Save class="icon" />保存题目</button>
        </div>
      </div>
    </div>
  </AppShell>
</template>

<style scoped>
.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 18px;
  padding: 22px 26px;
  border-radius: 18px;
  background:
    radial-gradient(600px 220px at 90% 10%, rgb(169 118 34 / 0.16), transparent 65%),
    linear-gradient(120deg, #14384a, #1b5265 60%, #17455c);
  color: #f4fafb;
  box-shadow: 0 18px 44px rgb(16 42 55 / 0.18);
  overflow: hidden;
}

.hero-kicker {
  color: #e0b15c;
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.24em;
}

.hero h2 {
  margin-top: 5px;
  font-size: 27px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.hero p {
  margin-top: 4px;
  color: #b9d1da;
  font-size: 12.5px;
}

.hero-stats {
  display: flex;
  gap: 0;
  flex: 0 0 auto;
}

.hero-stats > div {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 80px;
  padding: 0 18px;
  border-left: 1px solid rgb(255 255 255 / 0.16);
}

.hero-stats b {
  font-size: 25px;
  font-weight: 600;
  color: #fff;
}

.hero-stats span {
  color: #a9c3cd;
  font-size: 10.5px;
}

.tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 16px;
  padding: 4px;
  width: fit-content;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
}

.tab {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-height: 36px;
  padding: 0 16px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  font-size: 13px;
}

.tab.is-active {
  background: var(--brand);
  color: #fff;
  box-shadow: 0 6px 14px rgb(23 69 92 / 0.18);
}

.tab .icon {
  width: 15px;
  height: 15px;
}

.role-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.role-row {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 10px 0;
  border-bottom: 1px solid var(--line);
}

.role-row:last-child {
  border-bottom: 0;
}

.role-row.compact {
  padding: 3px 0;
}

.role-avatar {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
  border-radius: 10px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 13px;
  font-weight: 600;
}

.role-avatar.alt {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--surface-mute);
  color: var(--muted);
  font-family: var(--font-num);
  font-size: 11px;
}

.role-row strong {
  display: block;
  font-size: 13px;
}

.role-row small {
  display: block;
  color: var(--muted);
  font-size: 11px;
}

.role-row .tag {
  margin-left: auto;
}

.check-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
  font-size: 13px;
}

.check-list > div {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ok {
  width: 15px;
  height: 15px;
  color: var(--green);
}

.w-50 {
  width: 50px;
}

.captain-input {
  max-width: 130px;
}

.kpi {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 15px 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}

.kpi-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--brand-soft);
  color: var(--brand);
}

.kpi-icon svg {
  width: 18px;
  height: 18px;
}

.kpi b {
  display: block;
  font-size: 21px;
  line-height: 1.1;
}

.kpi small {
  color: var(--muted);
  font-size: 11px;
}

.search {
  width: 190px;
}

.bank-table {
  max-height: 480px;
}

.bank-title {
  min-width: 280px;
  max-width: 460px;
}

.empty-cell {
  padding: 30px;
  text-align: center;
  color: var(--muted);
}

.stage-config {
  display: flex;
  flex-direction: column;
  gap: 0;
  padding: 0;
}

.stage-config-row {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  border-bottom: 1px solid var(--line);
}

.stage-config-row:last-child {
  border-bottom: 0;
}

.stage-index {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex: 0 0 auto;
  border-radius: 10px;
  background: var(--surface-mute);
  color: var(--muted);
  font-size: 12px;
}

.stage-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}

.stage-info strong {
  font-size: 14px;
}

.stage-info span {
  color: var(--muted);
  font-size: 12px;
}

.stage-info .tag {
  width: fit-content;
  margin-top: 4px;
}

.stage-fields {
  display: flex;
  gap: 12px;
  flex: 0 0 auto;
}

.stage-fields .field {
  width: 110px;
}

@media (max-width: 900px) {
  .hero {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-stats {
    width: 100%;
  }

  .hero-stats > div {
    flex: 1;
    min-width: 0;
    padding: 0 10px;
  }

  .stage-config-row {
    align-items: flex-start;
    flex-wrap: wrap;
  }

  .stage-fields {
    width: 100%;
    padding-left: 54px;
  }
}

/* ===== 题库 / 赛程（对齐原型 V4） ===== */
.bank-layout {
  display: grid;
  grid-template-columns: minmax(270px, 0.8fr) minmax(0, 1.5fr);
  gap: 14px;
  align-items: start;
}

.bank-layout > .panel {
  min-width: 0;
}

.upload-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.bank-tip {
  margin: 10px 0 12px;
}

.pending-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  height: 430px;
  overflow-y: auto;
}

.pending-row,
.assigned-row,
.pool-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
}

.pending-main,
.assigned-row > div,
.pool-row > div {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.pending-main strong,
.assigned-row strong,
.pool-row strong {
  overflow: hidden;
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.pending-main small,
.assigned-row small,
.pool-row small {
  color: var(--muted);
  font-size: 10.5px;
}

.pending-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 0 0 auto;
}

.empty-hint {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 100%;
  min-height: 100px;
  color: var(--muted);
  font-size: 12px;
  text-align: center;
}

.empty-hint .icon {
  width: 20px;
  height: 20px;
  color: #9fb3c0;
}

.empty-cell {
  padding: 26px 10px !important;
  color: var(--muted);
  text-align: center;
}

.bank-tools {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  padding: 10px 13px;
  border-bottom: 1px solid var(--line);
}

.bank-tools .select {
  width: 118px;
}

.bank-tools .bank-search {
  width: 180px;
}

.bank-table {
  height: 430px;
}

.check-cell {
  width: 34px;
  text-align: center;
}

.row-check {
  width: 15px;
  height: 15px;
  margin: 0;
  accent-color: var(--brand);
}

.table tbody tr.is-selected {
  background: var(--brand-soft);
}

.bank-title {
  max-width: 360px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.link-button {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--brand);
  font-size: 11.5px;
  cursor: pointer;
}

.link-button + .link-button {
  margin-left: 8px;
}

.link-button.danger {
  color: var(--danger, #b4442f);
}

.link-button:hover {
  text-decoration: underline;
}

.schedule-page {
  gap: 12px;
}

.schedule-rounds {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 7px;
}

.schedule-round {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-height: 54px;
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink);
  text-align: left;
  cursor: pointer;
}

.schedule-round span {
  font-size: 12.5px;
  font-weight: 500;
}

.schedule-round small {
  color: var(--muted);
  font-size: 10px;
}

.schedule-round.is-active {
  border-color: var(--brand);
  background: var(--brand-soft);
  color: var(--brand-strong);
}

.schedule-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px;
  min-height: 520px;
}

.schedule-main > .panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.schedule-main > .panel > .panel-head {
  align-items: flex-start;
}

.schedule-main .panel-head h2 {
  font-size: 17px;
}

.schedule-main .panel-head .subtle {
  display: block;
  margin-top: 3px;
}

.schedule-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
  min-height: 0;
}

.schedule-tools {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex-wrap: wrap;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--line);
}

.schedule-tools .field {
  margin: 0;
}

.schedule-tools .input {
  width: 76px;
}

.schedule-assigned,
.schedule-pool {
  display: flex;
  flex-direction: column;
  gap: 7px;
  flex: 1;
  min-height: 300px;
  max-height: 360px;
  overflow-y: auto;
}

.schedule-pool {
  min-height: 380px;
  max-height: 430px;
}

.assigned-row,
.pool-row {
  flex: 0 0 auto;
}

.assigned-row .link-button {
  flex: 0 0 auto;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 80;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgb(10 29 39 / 0.48);
  backdrop-filter: blur(3px);
}

.modal-card {
  width: min(660px, 100%);
  max-height: calc(100vh - 40px);
  display: flex;
  flex-direction: column;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: 0 24px 60px rgb(14 38 50 / 0.22);
  overflow: hidden;
}

.modal-head,
.modal-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--line);
}

.modal-foot {
  border-top: 1px solid var(--line);
  border-bottom: 0;
  justify-content: flex-end;
}

.modal-head h2 {
  font-size: 17px;
}

.modal-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px 20px;
  overflow-y: auto;
}

.modal-body .field {
  margin: 0;
}

.icon-button {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--muted);
  cursor: pointer;
}

.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

@media (max-width: 1080px) {
  .bank-layout,
  .schedule-main {
    grid-template-columns: 1fr;
  }

  .schedule-rounds {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .bank-table,
  .pending-list {
    height: auto;
    max-height: 420px;
  }
}

@media (max-width: 760px) {
  .schedule-rounds {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .bank-tools .bank-search {
    width: 100%;
  }

  .grid-2 {
    grid-template-columns: 1fr;
  }
}

/* ===== 队伍与权限：原型 V4 表格 ===== */
.teams-table .position-cell {
  width: 230px;
}

.teams-table .page-cell {
  width: 220px;
}

.teams-table td {
  padding-top: 9px;
  padding-bottom: 9px;
}

.teams-table .person-input {
  width: 100%;
  max-width: 320px;
}

.teams-table td small {
  display: block;
  margin-top: 4px;
}

.teams-note {
  padding-top: 10px;
  padding-bottom: 12px;
  border-top: 1px solid var(--line);
}

.teams-note p {
  margin: 0;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
</style>
