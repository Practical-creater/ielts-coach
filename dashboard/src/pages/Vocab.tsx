import type { AllData } from '../App'
import VocabDueCards from '../components/VocabDueCards'
import { Card } from '../components/TrendChart'

export default function Vocab({ data }: { data: AllData }) {
  const today = new Date().toISOString().slice(0, 10)
  const due = data.vocab
    .filter((c) => c.due_date <= today)
    .sort((a, b) => a.due_date.localeCompare(b.due_date))

  return (
    <>
      <VocabDueCards cards={data.vocab} />
      <Card title={`今日到期 (${due.length})`}>
        {due.length === 0 ? (
          <div style={{ color: '#7d8590', padding: 12 }}>
            没有到期卡片 — 跑 /ielts-vocab add 添加更多词
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 8 }}>
            {due.slice(0, 60).map((c) => (
              <div key={c.id} style={{
                border: '1px solid #21262d', borderRadius: 6, padding: 10,
                background: '#0f1419',
              }}>
                <div style={{ fontWeight: 600, marginBottom: 2 }}>{c.word}</div>
                <div style={{ color: '#7d8590', fontSize: 12, marginBottom: 4 }}>{c.definition}</div>
                <div style={{ fontSize: 10, color: '#7d8590' }}>
                  ef {c.ef.toFixed(2)} · interval {c.interval}d · reps {c.reps}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </>
  )
}
