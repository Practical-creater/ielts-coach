// Pure derived computations for the dashboard. No I/O, no React.

import type {
  DailySnapshot, ErrorEvent, EssayMeta, IeltsConfig, VocabCard,
} from '../schemas'

export function daysToExam(cfg: IeltsConfig | undefined, today: Date = new Date()): number | null {
  if (!cfg?.exam_date) return null
  const exam = new Date(cfg.exam_date)
  const ms = exam.getTime() - today.getTime()
  return Math.ceil(ms / (1000 * 60 * 60 * 24))
}

// Trend chart input: latest 30 days of writing scores
export interface TrendPoint {
  date: string
  overall: number | null
  tr: number | null
  cc: number | null
  lr: number | null
  gra: number | null
}

export function trendFromSnapshots(snaps: DailySnapshot[]): TrendPoint[] {
  return snaps.map((s) => ({
    date: s.date,
    overall: s.writing_latest_overall ?? null,
    tr: s.writing_latest_tr ?? null,
    cc: s.writing_latest_cc ?? null,
    lr: s.writing_latest_lr ?? null,
    gra: s.writing_latest_gra ?? null,
  }))
}

// Radar input: current band per skill vs target
export interface RadarRow {
  subject: 'L' | 'R' | 'W' | 'S'
  current: number
  target: number
}

function accuracyToBand(acc: number | null | undefined): number | null {
  if (acc === null || acc === undefined) return null
  const tiers: [number, number][] = [
    [0.95, 9.0], [0.90, 8.5], [0.85, 8.0], [0.80, 7.5],
    [0.73, 7.0], [0.65, 6.5], [0.55, 6.0], [0.45, 5.5],
  ]
  for (const [t, b] of tiers) if (acc >= t) return b
  return 5.0
}

export function radarRows(
  cfg: IeltsConfig | undefined,
  snaps: DailySnapshot[],
): RadarRow[] {
  if (!cfg) return []
  const latest = snaps[snaps.length - 1]
  const w = latest?.writing_latest_overall ?? cfg.current_levels.W ?? 0
  const r = accuracyToBand(latest?.reading_latest_accuracy) ?? cfg.current_levels.R ?? 0
  const l = accuracyToBand(latest?.listening_latest_accuracy) ?? cfg.current_levels.L ?? 0
  const s = cfg.current_levels.S ?? 0
  return [
    { subject: 'L', current: l, target: cfg.target_band },
    { subject: 'R', current: r, target: cfg.target_band },
    { subject: 'W', current: w, target: cfg.target_band },
    { subject: 'S', current: s, target: cfg.target_band },
  ]
}

// Heatmap: rows = error tags, cols = ISO week strings (last 8)
export interface HeatmapCell {
  tag: string
  week: string
  count: number
}

function isoWeek(d: Date): string {
  // Returns YYYY-Www (ISO 8601 week)
  const date = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()))
  const day = date.getUTCDay() || 7
  date.setUTCDate(date.getUTCDate() + 4 - day)
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1))
  const weekNo = Math.ceil(((date.getTime() - yearStart.getTime()) / 86400000 + 1) / 7)
  return `${date.getUTCFullYear()}-W${String(weekNo).padStart(2, '0')}`
}

export function heatmapData(events: ErrorEvent[], weeks = 8): {
  rows: string[]
  cols: string[]
  data: HeatmapCell[]
} {
  const today = new Date()
  const cols: string[] = []
  for (let i = weeks - 1; i >= 0; i--) {
    const d = new Date(today)
    d.setDate(today.getDate() - i * 7)
    cols.push(isoWeek(d))
  }
  const colSet = new Set(cols)
  const cellMap = new Map<string, number>()
  for (const ev of events) {
    const w = isoWeek(new Date(ev.date))
    if (!colSet.has(w)) continue
    const key = `${ev.tag}|${w}`
    cellMap.set(key, (cellMap.get(key) ?? 0) + 1)
  }
  // Rows = the tags that actually appear in window, ordered by total descending
  const rowTotals = new Map<string, number>()
  for (const [key, c] of cellMap) {
    const tag = key.split('|')[0]
    rowTotals.set(tag, (rowTotals.get(tag) ?? 0) + c)
  }
  const rows = [...rowTotals.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([tag]) => tag)

  const data: HeatmapCell[] = []
  for (const r of rows) {
    for (const c of cols) {
      const v = cellMap.get(`${r}|${c}`) ?? 0
      data.push({ tag: r, week: c, count: v })
    }
  }
  return { rows, cols, data }
}

// Vocab: today's due + 7-day projection
export function vocabDue(cards: VocabCard[], today: Date = new Date()): {
  due_today: number
  projection: { date: string; count: number }[]
  total: number
} {
  const todayStr = today.toISOString().slice(0, 10)
  const due_today = cards.filter((c) => c.due_date <= todayStr).length
  const proj: { date: string; count: number }[] = []
  for (let i = 0; i < 7; i++) {
    const d = new Date(today)
    d.setDate(today.getDate() + i)
    const stem = d.toISOString().slice(0, 10)
    proj.push({ date: stem, count: cards.filter((c) => c.due_date === stem).length })
  }
  return { due_today, projection: proj, total: cards.length }
}

// Used by ErrorNotebook
export function topErrors(events: ErrorEvent[], n = 10): { tag: string; count: number }[] {
  const c = new Map<string, number>()
  for (const ev of events) c.set(ev.tag, (c.get(ev.tag) ?? 0) + 1)
  return [...c.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([tag, count]) => ({ tag, count }))
}

// Today's recommendation banner — same heuristic as lib/status.py, kept in sync
export function todayRecommendation(
  cfg: IeltsConfig | undefined,
  snaps: DailySnapshot[],
  cards: VocabCard[],
): string {
  if (!cfg) return '运行 /ielts 完成初始化'
  const latest = snaps[snaps.length - 1]
  const parts: string[] = []
  if (latest) {
    const gaps: Record<string, number> = {}
    if (latest.listening_latest_accuracy != null && latest.listening_latest_accuracy < 0.7)
      gaps['听力'] = latest.listening_latest_accuracy
    if (latest.reading_latest_accuracy != null && latest.reading_latest_accuracy < 0.7)
      gaps['阅读'] = latest.reading_latest_accuracy
    const keys = Object.keys(gaps)
    if (keys.length) {
      const worst = keys.reduce((a, b) => (gaps[a] < gaps[b] ? a : b))
      parts.push(`${worst}精听`)
    }
  }
  const due = vocabDue(cards).due_today
  if (due > 0) parts.push(`${Math.min(due, 30)}词`)
  if (parts.length === 0) parts.push('1 篇 Task 2 批改')
  return parts.join(' + ')
}

// Bridge for components that just want one essay per date (latest)
export function latestEssayByDate(essays: EssayMeta[]): EssayMeta[] {
  const byDate = new Map<string, EssayMeta>()
  for (const e of essays) {
    const prev = byDate.get(e.date)
    if (!prev || e.essay_id > prev.essay_id) byDate.set(e.date, e)
  }
  return [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date))
}
