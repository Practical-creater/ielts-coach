import {
  Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import type { VocabCard } from '../schemas'
import { vocabDue } from '../lib/compute'
import { Card, EmptyState } from './TrendChart'

export default function VocabDueCards({ cards }: { cards: VocabCard[] }) {
  if (cards.length === 0) {
    return <EmptyState label="词卡复习" hint="跑 /ielts-vocab add 添加第一批词" />
  }
  const due = vocabDue(cards)
  return (
    <Card title="词卡复习（今日 + 7 天预测）">
      <div style={{ display: 'flex', gap: 24, marginBottom: 16, alignItems: 'baseline' }}>
        <div>
          <div style={{ fontSize: 48, fontWeight: 600, color: due.due_today > 0 ? '#f85149' : '#3fb950' }}>
            {due.due_today}
          </div>
          <div style={{ color: '#7d8590' }}>今日待复习 / {due.total} 总卡</div>
        </div>
      </div>
      <ResponsiveContainer width="100%" height={140}>
        <BarChart data={due.projection}>
          <CartesianGrid stroke="#21262d" strokeDasharray="3 3" />
          <XAxis dataKey="date" stroke="#7d8590" fontSize={10} />
          <YAxis stroke="#7d8590" fontSize={10} allowDecimals={false} />
          <Tooltip contentStyle={{ background: '#161b22', border: '1px solid #21262d' }} />
          <Bar dataKey="count" fill="#58a6ff" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  )
}
