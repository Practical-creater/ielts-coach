import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import type { DailySnapshot } from '../schemas'
import { trendFromSnapshots } from '../lib/compute'

export default function TrendChart({ snapshots }: { snapshots: DailySnapshot[] }) {
  const data = trendFromSnapshots(snapshots)
  if (data.length === 0) {
    return <EmptyState label="写作趋势" hint="批改第一篇作文后会出现" />
  }
  return (
    <Card title="写作分数趋势（总分 + 四维）">
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data}>
          <CartesianGrid stroke="#21262d" strokeDasharray="3 3" />
          <XAxis dataKey="date" stroke="#7d8590" fontSize={11} />
          <YAxis domain={[4, 9]} stroke="#7d8590" fontSize={11} />
          <Tooltip contentStyle={{ background: '#161b22', border: '1px solid #21262d' }} />
          <Legend />
          <Line type="monotone" dataKey="overall" stroke="#58a6ff" strokeWidth={2} dot={{ r: 3 }} connectNulls />
          <Line type="monotone" dataKey="tr" stroke="#3fb950" strokeWidth={1} dot={false} connectNulls />
          <Line type="monotone" dataKey="cc" stroke="#d29922" strokeWidth={1} dot={false} connectNulls />
          <Line type="monotone" dataKey="lr" stroke="#f85149" strokeWidth={1} dot={false} connectNulls />
          <Line type="monotone" dataKey="gra" stroke="#a371f7" strokeWidth={1} dot={false} connectNulls />
        </LineChart>
      </ResponsiveContainer>
    </Card>
  )
}

export function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{
      background: '#161b22',
      border: '1px solid #21262d',
      borderRadius: 8,
      padding: 16,
      marginBottom: 16,
    }}>
      <div style={{ fontSize: 14, color: '#7d8590', marginBottom: 12 }}>{title}</div>
      {children}
    </div>
  )
}

export function EmptyState({ label, hint }: { label: string; hint: string }) {
  return (
    <Card title={label}>
      <div style={{ padding: '40px 16px', textAlign: 'center', color: '#7d8590' }}>
        {hint}
      </div>
    </Card>
  )
}
