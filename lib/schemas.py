"""Pydantic schemas for every persisted IELTS data type.

Each model here has a 1:1 zod equivalent in dashboard/src/schemas.ts. Field
names, types, and constraints MUST stay in sync — when you change one side,
change the other and update the cross-reference comment.

Schema version is tracked at the file level (SCHEMA_VERSION) so we can migrate
older data without breaking the loaders.
"""

from __future__ import annotations

from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = 1

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

Locale = Literal["zh-CN", "en-US"]


class IeltsConfig(BaseModel):
    """~/.ielts/config.json — set by the first-run wizard.

    zod equivalent: IeltsConfigSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    target_band: float = Field(ge=4.0, le=9.0)
    exam_date: Date | None = None  # nullable: user might not have a fixed date
    current_levels: dict[Literal["L", "R", "W", "S"], float] = Field(
        description="Self-reported or last-measured band per skill (0–9)."
    )
    locale: Locale = "zh-CN"


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------

TaskType = Literal["Task 1", "Task 2"]
Module = Literal["Academic", "General Training"]
ESSAY_ID_PATTERN = r"^essay-\d{8}-\d{3}$"


class EssayMeta(BaseModel):
    """Frontmatter stored at the top of every ~/.ielts/writing/*.md file.

    The essay body (prompt + user text + AI report) follows the frontmatter as
    markdown; only the metadata is schema-validated.

    zod equivalent: EssayMetaSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    essay_id: str = Field(pattern=ESSAY_ID_PATTERN)
    date: Date
    task_type: TaskType
    module: Module
    prompt_title: str = Field(min_length=1, max_length=500)
    word_count: int = Field(ge=50, le=2000)
    band_overall: float = Field(ge=0, le=9)
    band_tr: float = Field(ge=0, le=9)
    band_cc: float = Field(ge=0, le=9)
    band_lr: float = Field(ge=0, le=9)
    band_gra: float = Field(ge=0, le=9)
    error_tags: list[str] = Field(default_factory=list)
    synonyms_used: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

ReadingQuestionType = Literal[
    "TFNG", "YNNG", "MatchingHeadings", "MatchingInformation",
    "MatchingFeatures", "SentenceCompletion", "SummaryCompletion",
    "MultipleChoice", "ListOfHeadings", "TableFlowChart",
]


class WrongQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    qid: str
    question_type: ReadingQuestionType
    user_answer: str
    correct_answer: str
    error_tag: str  # e.g. "tfng:false-vs-ng"


class SynonymPair(BaseModel):
    """Single source/target pair extracted from a reading or writing session."""

    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    context: str | None = None  # optional source sentence


class ReadingSession(BaseModel):
    """~/.ielts/reading/YYYY-MM-DD_passage-NNN.json

    zod equivalent: ReadingSessionSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    session_id: str
    date: Date
    passage_title: str
    module: Module
    total_questions: int = Field(ge=1, le=40)
    correct_count: int = Field(ge=0, le=40)
    wrong_questions: list[WrongQuestion] = Field(default_factory=list)
    synonyms_extracted: list[SynonymPair] = Field(default_factory=list)
    error_types: dict[str, int] = Field(default_factory=dict)
    estimated_band: float | None = Field(default=None, ge=0, le=9)


# ---------------------------------------------------------------------------
# Speaking
# ---------------------------------------------------------------------------

SpeakingPart = Literal["Part 1", "Part 2", "Part 3"]


class SpeakingSession(BaseModel):
    """~/.ielts/speaking/YYYY-MM-DD_topic-NNN.json

    zod equivalent: SpeakingSessionSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    session_id: str
    date: Date
    part: SpeakingPart
    topic: str
    universal_story_used: str | None = None  # e.g. "travel" / "person"
    expressions: list[str] = Field(default_factory=list)
    self_assessed_band: float | None = Field(default=None, ge=0, le=9)


# ---------------------------------------------------------------------------
# Listening
# ---------------------------------------------------------------------------

ListeningQuestionType = Literal[
    "FormCompletion", "NoteCompletion", "MultipleChoice", "Matching",
    "PlanMapDiagram", "SentenceCompletion", "SummaryCompletion",
]


class ListeningWrongQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    qid: str
    question_type: ListeningQuestionType
    user_answer: str
    correct_answer: str
    error_tag: str  # e.g. "lst:synonym-missed"


class ListeningSession(BaseModel):
    """~/.ielts/listening/YYYY-MM-DD_set-NNN.json

    zod equivalent: ListeningSessionSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    session_id: str
    date: Date
    title: str
    section: Literal["Section 1", "Section 2", "Section 3", "Section 4"] | None = None
    total_questions: int = Field(ge=1, le=40)
    correct_count: int = Field(ge=0, le=40)
    wrong_questions: list[ListeningWrongQuestion] = Field(default_factory=list)
    error_types: dict[str, int] = Field(default_factory=dict)
    estimated_band: float | None = Field(default=None, ge=0, le=9)


# ---------------------------------------------------------------------------
# Errors / Synonyms event streams (JSONL records)
# ---------------------------------------------------------------------------

Subject = Literal["writing", "reading", "speaking", "listening"]


class ErrorEvent(BaseModel):
    """One row in ~/.ielts/errors/tagged.jsonl. Append-only."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    date: Date
    subject: Subject
    tag: str  # must exist in references/common_errors_tags.json
    evidence: str = ""  # one-line sentence or snippet
    source_id: str  # essay_id / session_id


class SynonymRecord(BaseModel):
    """One row in ~/.ielts/synonyms/library.jsonl. Deduplicated by (source, target)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    first_seen: Date
    source: str
    target: str
    subject: Subject
    contexts: list[str] = Field(default_factory=list)
    seen_count: int = 1


# ---------------------------------------------------------------------------
# Vocab (SM-2 cards)
# ---------------------------------------------------------------------------

VocabSource = Literal["essay", "reading", "listening", "manual"]


class VocabCard(BaseModel):
    """One row in ~/.ielts/vocab/cards.jsonl.

    SM-2 fields follow the standard algorithm — see lib/sm2.py.

    zod equivalent: VocabCardSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str  # uuid4 hex
    word: str = Field(min_length=1)
    definition: str
    example: str = ""
    synonyms: list[str] = Field(default_factory=list)
    source: VocabSource
    source_ref: str = ""  # e.g. "essay-20260528-001" / "manual"
    ef: float = Field(default=2.5, ge=1.3)
    interval: int = Field(default=0, ge=0)  # days
    reps: int = Field(default=0, ge=0)
    due_date: Date
    last_reviewed: Date | None = None


class VocabReview(BaseModel):
    """One row in ~/.ielts/vocab/reviews.jsonl."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    card_id: str
    reviewed_at: Date
    quality: int = Field(ge=0, le=5)
    ef_before: float
    ef_after: float
    interval_before: int
    interval_after: int


# ---------------------------------------------------------------------------
# Daily snapshot (the rollup the dashboard reads for trend charts)
# ---------------------------------------------------------------------------


class DailySnapshot(BaseModel):
    """~/.ielts/snapshots/daily/YYYY-MM-DD.json

    Aggregated metrics for one day. Rebuilt from scratch when bump_today() is
    called, so it always reflects the current state of the source files.

    zod equivalent: DailySnapshotSchema in dashboard/src/schemas.ts
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    date: Date
    writing_essays_today: int = 0
    writing_latest_overall: float | None = None
    writing_latest_tr: float | None = None
    writing_latest_cc: float | None = None
    writing_latest_lr: float | None = None
    writing_latest_gra: float | None = None
    reading_sessions_today: int = 0
    reading_latest_accuracy: float | None = None
    listening_sessions_today: int = 0
    listening_latest_accuracy: float | None = None
    speaking_sessions_today: int = 0
    vocab_due_today: int = 0
    vocab_total: int = 0
    vocab_reviewed_today: int = 0
    error_tag_counts: dict[str, int] = Field(default_factory=dict)
