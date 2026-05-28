// Loads ~/.ielts/ data through Vite's /@fs/ endpoint and validates with zod.
//
// Each loader returns { items, warnings } so the UI can render the good rows
// AND surface the count of bad ones in a corner badge — never blocking.

import {
  DailySnapshotSchema, EssayMetaSchema, ErrorEventSchema,
  ListeningSessionSchema, ReadingSessionSchema, SpeakingSessionSchema,
  SynonymRecordSchema, VocabCardSchema,
  type DailySnapshot, type EssayMeta, type ErrorEvent,
  type ListeningSession, type ReadingSession, type SpeakingSession,
  type SynonymRecord, type VocabCard,
} from '../schemas'

const IELTS_HOME: string = (import.meta as any).env.IELTS_HOME

function fsUrl(rel: string): string {
  // Vite serves whitelisted absolute paths via /@fs/<absolute>
  return `/@fs${IELTS_HOME}/${rel}`
}

export interface LoadResult<T> {
  items: T[]
  warnings: string[]
}

// ---------------------------------------------------------------------------
// Directory listing
// ---------------------------------------------------------------------------

// Vite doesn't expose a directory-listing endpoint, so we fetch a sidecar
// `index.json` we write alongside each data dir. If missing, we fall back to
// trying a handful of conventional filename patterns and skip 404s silently.
//
// For snapshots specifically we generate the list client-side by guessing the
// last 60 calendar days — cheap and always-fresh.
async function listSnapshots(): Promise<string[]> {
  const out: string[] = []
  const today = new Date()
  for (let i = 0; i < 60; i++) {
    const d = new Date(today)
    d.setDate(today.getDate() - i)
    out.push(d.toISOString().slice(0, 10) + '.json')
  }
  return out
}

async function fetchJsonIfExists<T>(url: string): Promise<T | null> {
  try {
    const r = await fetch(url)
    if (!r.ok) return null
    return (await r.json()) as T
  } catch {
    return null
  }
}

async function fetchTextIfExists(url: string): Promise<string | null> {
  try {
    const r = await fetch(url)
    if (!r.ok) return null
    return await r.text()
  } catch {
    return null
  }
}

// ---------------------------------------------------------------------------
// Public loaders
// ---------------------------------------------------------------------------

export async function loadConfig(): Promise<LoadResult<any>> {
  const data = await fetchJsonIfExists(fsUrl('config.json'))
  if (data === null) {
    return { items: [], warnings: ['config.json missing — run /ielts to initialize'] }
  }
  const { IeltsConfigSchema } = await import('../schemas')
  const parsed = IeltsConfigSchema.safeParse(data)
  if (!parsed.success) {
    return { items: [], warnings: [`config.json: ${parsed.error.message}`] }
  }
  return { items: [parsed.data], warnings: [] }
}

export async function loadSnapshots(): Promise<LoadResult<DailySnapshot>> {
  const candidates = await listSnapshots()
  const items: DailySnapshot[] = []
  const warnings: string[] = []
  // Fetch in parallel — even with 60 candidates that's a quick batch on localhost
  const results = await Promise.all(
    candidates.map((name) =>
      fetchJsonIfExists(fsUrl(`snapshots/daily/${name}`)).then((d) => [name, d] as const),
    ),
  )
  for (const [name, data] of results) {
    if (data === null) continue
    const parsed = DailySnapshotSchema.safeParse(data)
    if (parsed.success) {
      items.push(parsed.data)
    } else {
      warnings.push(`snapshots/daily/${name}: ${parsed.error.message}`)
    }
  }
  // Oldest first
  items.sort((a, b) => a.date.localeCompare(b.date))
  return { items, warnings }
}

// Essays: try `index.json` first (a one-line sidecar we *could* maintain),
// otherwise sweep the last 120 days × up to 9 essays per day. Cheap on
// localhost and very tolerant of gaps.
export async function loadEssays(): Promise<LoadResult<EssayMeta>> {
  const items: EssayMeta[] = []
  const warnings: string[] = []
  const today = new Date()
  const urls: string[] = []
  for (let i = 0; i < 120; i++) {
    const d = new Date(today)
    d.setDate(today.getDate() - i)
    const stem = d.toISOString().slice(0, 10)
    for (let n = 1; n <= 9; n++) {
      urls.push(`writing/${stem}_essay-${String(n).padStart(3, '0')}.md`)
    }
  }
  const results = await Promise.all(
    urls.map((u) => fetchTextIfExists(fsUrl(u)).then((d) => [u, d] as const)),
  )
  for (const [u, text] of results) {
    if (text === null) continue
    const meta = parseEssayFrontmatter(text)
    if (meta === null) continue
    const parsed = EssayMetaSchema.safeParse(meta)
    if (parsed.success) items.push(parsed.data)
    else warnings.push(`${u}: ${parsed.error.message}`)
  }
  items.sort((a, b) => (a.date + a.essay_id).localeCompare(b.date + b.essay_id))
  return { items, warnings }
}

function parseEssayFrontmatter(text: string): Record<string, unknown> | null {
  if (!text.startsWith('---')) return null
  const end = text.indexOf('\n---', 3)
  if (end < 0) return null
  const fm = text.slice(3, end).trim()
  const out: Record<string, unknown> = {}
  for (const line of fm.split('\n')) {
    const idx = line.indexOf(':')
    if (idx < 0) continue
    const key = line.slice(0, idx).trim()
    const raw = line.slice(idx + 1).trim()
    if (raw.startsWith('[') && raw.endsWith(']')) {
      const inner = raw.slice(1, -1).trim()
      out[key] = inner
        ? inner.split(',').map((x) => x.trim().replace(/^["']|["']$/g, ''))
        : []
    } else if (raw.startsWith('"') && raw.endsWith('"')) {
      out[key] = raw.slice(1, -1)
    } else if (raw === 'true' || raw === 'false') {
      out[key] = raw === 'true'
    } else if (/^-?\d+(\.\d+)?$/.test(raw)) {
      out[key] = Number(raw)
    } else {
      out[key] = raw
    }
  }
  return out
}

async function loadJsonFilesByDate<T>(
  dir: string,
  pattern: (stem: string, n: number) => string,
  schema: { safeParse(v: unknown): { success: true; data: T } | { success: false; error: { message: string } } },
  maxDays = 120,
  maxPerDay = 5,
): Promise<LoadResult<T>> {
  const items: T[] = []
  const warnings: string[] = []
  const today = new Date()
  const urls: string[] = []
  for (let i = 0; i < maxDays; i++) {
    const d = new Date(today)
    d.setDate(today.getDate() - i)
    const stem = d.toISOString().slice(0, 10)
    for (let n = 1; n <= maxPerDay; n++) {
      urls.push(`${dir}/${pattern(stem, n)}`)
    }
  }
  const results = await Promise.all(
    urls.map((u) => fetchJsonIfExists(fsUrl(u)).then((d) => [u, d] as const)),
  )
  for (const [u, data] of results) {
    if (data === null) continue
    const parsed = schema.safeParse(data)
    if (parsed.success) items.push(parsed.data)
    else warnings.push(`${u}: ${parsed.error.message}`)
  }
  return { items, warnings }
}

export async function loadReadings(): Promise<LoadResult<ReadingSession>> {
  return loadJsonFilesByDate(
    'reading',
    (stem, n) => `${stem}_passage-${String(n).padStart(3, '0')}.json`,
    ReadingSessionSchema,
  )
}

export async function loadListenings(): Promise<LoadResult<ListeningSession>> {
  return loadJsonFilesByDate(
    'listening',
    (stem, n) => `${stem}_set-${String(n).padStart(3, '0')}.json`,
    ListeningSessionSchema,
  )
}

export async function loadSpeakings(): Promise<LoadResult<SpeakingSession>> {
  return loadJsonFilesByDate(
    'speaking',
    (stem, n) => `${stem}_topic-${String(n).padStart(3, '0')}.json`,
    SpeakingSessionSchema,
  )
}

async function loadJsonl<T>(
  rel: string,
  schema: { safeParse(v: unknown): { success: true; data: T } | { success: false; error: { message: string } } },
): Promise<LoadResult<T>> {
  const text = await fetchTextIfExists(fsUrl(rel))
  if (text === null) return { items: [], warnings: [] }
  const items: T[] = []
  const warnings: string[] = []
  text.split('\n').forEach((line, i) => {
    if (!line.trim()) return
    let parsed: unknown
    try {
      parsed = JSON.parse(line)
    } catch {
      warnings.push(`${rel}:${i + 1}: invalid JSON`)
      return
    }
    const res = schema.safeParse(parsed)
    if (res.success) items.push(res.data)
    else warnings.push(`${rel}:${i + 1}: ${res.error.message}`)
  })
  return { items, warnings }
}

export const loadErrorEvents = (): Promise<LoadResult<ErrorEvent>> =>
  loadJsonl('errors/tagged.jsonl', ErrorEventSchema)

export const loadSynonyms = (): Promise<LoadResult<SynonymRecord>> =>
  loadJsonl('synonyms/library.jsonl', SynonymRecordSchema)

export const loadVocabCards = (): Promise<LoadResult<VocabCard>> =>
  loadJsonl('vocab/cards.jsonl', VocabCardSchema)
