// ---------------------------------------------------------------------------
// zod schemas — kept in lock-step with lib/schemas.py.
// When you change a model on either side, change the other too. The Python
// side documents the cross-reference in its docstrings.
// ---------------------------------------------------------------------------

import { z } from 'zod'

export const SCHEMA_VERSION = 1

// IeltsConfig (lib/schemas.py: IeltsConfig)
export const IeltsConfigSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  target_band: z.number().min(4).max(9),
  exam_date: z.string().date().nullable().optional(),
  current_levels: z.object({
    L: z.number().min(0).max(9).optional(),
    R: z.number().min(0).max(9).optional(),
    W: z.number().min(0).max(9).optional(),
    S: z.number().min(0).max(9).optional(),
  }),
  locale: z.enum(['zh-CN', 'en-US']).default('zh-CN'),
})
export type IeltsConfig = z.infer<typeof IeltsConfigSchema>

// EssayMeta (lib/schemas.py: EssayMeta)
export const EssayMetaSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  essay_id: z.string().regex(/^essay-\d{8}-\d{3}$/),
  date: z.string().date(),
  task_type: z.enum(['Task 1', 'Task 2']),
  module: z.enum(['Academic', 'General Training']),
  prompt_title: z.string().min(1).max(500),
  word_count: z.number().int().min(50).max(2000),
  band_overall: z.number().min(0).max(9),
  band_tr: z.number().min(0).max(9),
  band_cc: z.number().min(0).max(9),
  band_lr: z.number().min(0).max(9),
  band_gra: z.number().min(0).max(9),
  error_tags: z.array(z.string()).default([]),
  synonyms_used: z.array(z.string()).default([]),
})
export type EssayMeta = z.infer<typeof EssayMetaSchema>

// ReadingSession
export const WrongQuestionSchema = z.object({
  qid: z.string(),
  question_type: z.enum([
    'TFNG', 'YNNG', 'MatchingHeadings', 'MatchingInformation',
    'MatchingFeatures', 'SentenceCompletion', 'SummaryCompletion',
    'MultipleChoice', 'ListOfHeadings', 'TableFlowChart',
  ]),
  user_answer: z.string(),
  correct_answer: z.string(),
  error_tag: z.string(),
})
export const SynonymPairSchema = z.object({
  source: z.string().min(1),
  target: z.string().min(1),
  context: z.string().nullable().optional(),
})
export const ReadingSessionSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  session_id: z.string(),
  date: z.string().date(),
  passage_title: z.string(),
  module: z.enum(['Academic', 'General Training']),
  total_questions: z.number().int().min(1).max(40),
  correct_count: z.number().int().min(0).max(40),
  wrong_questions: z.array(WrongQuestionSchema).default([]),
  synonyms_extracted: z.array(SynonymPairSchema).default([]),
  error_types: z.record(z.string(), z.number().int()).default({}),
  estimated_band: z.number().min(0).max(9).nullable().optional(),
})
export type ReadingSession = z.infer<typeof ReadingSessionSchema>

// SpeakingSession
export const SpeakingSessionSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  session_id: z.string(),
  date: z.string().date(),
  part: z.enum(['Part 1', 'Part 2', 'Part 3']),
  topic: z.string(),
  universal_story_used: z.string().nullable().optional(),
  expressions: z.array(z.string()).default([]),
  self_assessed_band: z.number().min(0).max(9).nullable().optional(),
})
export type SpeakingSession = z.infer<typeof SpeakingSessionSchema>

// ListeningSession
export const ListeningWrongQuestionSchema = z.object({
  qid: z.string(),
  question_type: z.enum([
    'FormCompletion', 'NoteCompletion', 'MultipleChoice', 'Matching',
    'PlanMapDiagram', 'SentenceCompletion', 'SummaryCompletion',
  ]),
  user_answer: z.string(),
  correct_answer: z.string(),
  error_tag: z.string(),
})
export const ListeningSessionSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  session_id: z.string(),
  date: z.string().date(),
  title: z.string(),
  section: z.enum(['Section 1', 'Section 2', 'Section 3', 'Section 4'])
    .nullable().optional(),
  total_questions: z.number().int().min(1).max(40),
  correct_count: z.number().int().min(0).max(40),
  wrong_questions: z.array(ListeningWrongQuestionSchema).default([]),
  error_types: z.record(z.string(), z.number().int()).default({}),
  estimated_band: z.number().min(0).max(9).nullable().optional(),
})
export type ListeningSession = z.infer<typeof ListeningSessionSchema>

// ErrorEvent (one line of errors/tagged.jsonl)
export const ErrorEventSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  date: z.string().date(),
  subject: z.enum(['writing', 'reading', 'speaking', 'listening']),
  tag: z.string(),
  evidence: z.string().default(''),
  source_id: z.string(),
})
export type ErrorEvent = z.infer<typeof ErrorEventSchema>

// SynonymRecord (one line of synonyms/library.jsonl)
export const SynonymRecordSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  first_seen: z.string().date(),
  source: z.string(),
  target: z.string(),
  subject: z.enum(['writing', 'reading', 'speaking', 'listening']),
  contexts: z.array(z.string()).default([]),
  seen_count: z.number().int().default(1),
})
export type SynonymRecord = z.infer<typeof SynonymRecordSchema>

// VocabCard
export const VocabCardSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  id: z.string(),
  word: z.string().min(1),
  definition: z.string(),
  example: z.string().default(''),
  synonyms: z.array(z.string()).default([]),
  source: z.enum(['essay', 'reading', 'listening', 'manual']),
  source_ref: z.string().default(''),
  ef: z.number().min(1.3).default(2.5),
  interval: z.number().int().min(0).default(0),
  reps: z.number().int().min(0).default(0),
  due_date: z.string().date(),
  last_reviewed: z.string().date().nullable().optional(),
})
export type VocabCard = z.infer<typeof VocabCardSchema>

// DailySnapshot
export const DailySnapshotSchema = z.object({
  schema_version: z.number().int().default(SCHEMA_VERSION),
  date: z.string().date(),
  writing_essays_today: z.number().int().default(0),
  writing_latest_overall: z.number().nullable().optional(),
  writing_latest_tr: z.number().nullable().optional(),
  writing_latest_cc: z.number().nullable().optional(),
  writing_latest_lr: z.number().nullable().optional(),
  writing_latest_gra: z.number().nullable().optional(),
  reading_sessions_today: z.number().int().default(0),
  reading_latest_accuracy: z.number().nullable().optional(),
  listening_sessions_today: z.number().int().default(0),
  listening_latest_accuracy: z.number().nullable().optional(),
  speaking_sessions_today: z.number().int().default(0),
  vocab_due_today: z.number().int().default(0),
  vocab_total: z.number().int().default(0),
  vocab_reviewed_today: z.number().int().default(0),
  error_tag_counts: z.record(z.string(), z.number().int()).default({}),
})
export type DailySnapshot = z.infer<typeof DailySnapshotSchema>
