import {
  PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart as RC,
  ResponsiveContainer, Tooltip,
} from 'recharts'
import type { DailySnapshot, IeltsConfig } from '../schemas'
import { radarRows } from '../lib/compute'
import { Card, EmptyState } from './TrendChart'

export default function RadarChart(
  { cfg, snapshots }: { cfg: IeltsConfig | undefined; snapshots: DailySnapshot[] },
) {
  if (!cfg) return <EmptyState label="四科雷达" hint="先在 /ielts 设置目标分" />
  const rows = radarRows(cfg, snapshots)
  return (
    <Card title="四科 vs 目标">
      <ResponsiveContainer width="100%" height={280}>
        <RC data={rows} outerRadius={90}>
          <PolarGrid stroke="#21262d" />
          <PolarAngleAxis dataKey="subject" stroke="#e6edf3" />
          <PolarRadiusAxis angle={90} domain={[4, 9]} stroke="#7d8590" tick={false} />
          <Radar name="目标" dataKey="target" stroke="#d29922" fill="#d29922" fillOpacity={0.15} />
          <Radar name="当前" dataKey="current" stroke="#58a6ff" fill="#58a6ff" fillOpacity={0.4} />
          <Tooltip contentStyle={{ background: '#161b22', border: '1px solid #21262d' }} />
        </RC>
      </ResponsiveContainer>
    </Card>
  )
}
