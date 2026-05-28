import type { AllData } from '../App'
import { daysToExam, todayRecommendation, vocabDue } from '../lib/compute'

export default function TopBar({ data }: { data: AllData }) {
  const days = daysToExam(data.config)
  const rec = todayRecommendation(data.config, data.snapshots, data.vocab)
  const due = vocabDue(data.vocab).due_today

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(4, 1fr)',
      gap: 16,
      marginBottom: 24,
    }}>
      <Stat label="距考试" value={days === null ? '未设定' : `D-${days}`} />
      <Stat label="目标分" value={data.config ? `🎯 ${data.config.target_band}` : '—'} />
      <Stat label="今日推荐" value={rec} />
      <Stat label="待复习词" value={`${due}`} subtle={`共 ${data.vocab.length}`} />
    </div>
  )
}

function Stat({ label, value, subtle }: { label: string; value: string; subtle?: string }) {
  return (
    <div style={{
      background: '#161b22',
      border: '1px solid #21262d',
      borderRadius: 8,
      padding: 16,
    }}>
      <div style={{ color: '#7d8590', fontSize: 12, marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: 24, fontWeight: 600 }}>{value}</div>
      {subtle && <div style={{ color: '#7d8590', fontSize: 12, marginTop: 4 }}>{subtle}</div>}
    </div>
  )
}
