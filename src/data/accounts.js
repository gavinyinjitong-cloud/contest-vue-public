/**
 * 本地 mock 账号（与现有 MVP 的账号口径保持一致）
 *
 * 注意：这是纯前端 mock 登录，账号密码会随构建产物下发，
 * 只用于演示角色路由与终端隔离。正式比赛必须由后端签发会话。
 */
import { JUDGES, TEAMS } from './mock'

export const ACCOUNTS = [
  {
    username: 'host',
    password: 'demo123',
    role: 'host',
    roleLabel: '主控 · 主持人',
    name: '刘成杰',
    home: '/admin/setup',
  },
  ...JUDGES.map((judge) => ({
    username: judge.account,
    password: 'demo123',
    role: 'judge',
    roleLabel: '裁判',
    name: judge.name,
    judgeId: judge.id,
    org: judge.org,
    home: '/judge',
  })),
  ...TEAMS.map((team) => ({
    username: team.id,
    password: 'demo123',
    role: 'team',
    roleLabel: '参赛队',
    name: team.name,
    teamId: team.id,
    home: '/player/tasks',
  })),
]

export const DEMO_GROUPS = [
  { label: '主控', accounts: ['host'], password: 'demo123', note: '赛事准备 / 赛事总控' },
  { label: '裁判', accounts: ['judge1', 'judge2', 'judge3', 'judge4', 'judge5'], password: 'demo123', note: '裁判评分终端' },
  {
    label: '参赛队',
    accounts: ['team1', 'team2', 'team3', 'team4', 'team5', 'team6', 'team7', 'team8'],
    password: 'demo123',
    note: '我的任务',
  },
  { label: '现场大屏', accounts: [], password: '', note: '免登录只读' },
]

export function toSessionUser(account) {
  return {
    username: account.username,
    role: account.role,
    roleLabel: account.roleLabel,
    name: account.name,
    judgeId: account.judgeId || '',
    teamId: account.teamId || '',
    org: account.org || '',
    home: account.home,
  }
}
