import type { ErrorEvent } from '../schemas'
import { heatmapData } from '../lib/compute'
import { Card, EmptyState } from './TrendChart'

// 0 → bg-#161b22 (transparent-ish), increasing toward #f85149
function colorFor(count: number, max: number): string {
  if (count === 0) return '#0f1419'
  const ratio = Math.min(1, count / Math.max(1, max))
  // simple alpha ramp on red
  const alpha = 0.15 + ratio * 0.75
  return `rgba(248, 81, 73, ${alpha.toFixed(2)})`
}

export default function ErrorHeatmap({ events }: { events: ErrorEvent[] }) {
  if (events.length === 0) {
    return <EmptyState label="错题标签热力（近 8 周）" hint="错题归档后会出现" />
  }
  const { rows, cols, data } = heatmapData(events, 8)
  const max = Math.max(...data.map((d) => d.count), 1)
  const cellByKey = new Map(data.map((d) => [`${d.tag}|${d.week}`, d.count]))

  return (
    <Card title="错题标签 × 周（近 8 周）">
      <div style={{ overflowX: 'auto' }}>
        <table style={{ borderCollapse: 'separate', borderSpacing: 2, fontSize: 11 }}>
          <thead>
            <tr>
              <th style={{ textAlign: 'left', color: '#7d8590', paddingRight: 12 }}>tag</th>
              {cols.map((c) => (
                <th key={c} style={{ color: '#7d8590', fontWeight: 400, padding: '0 4px' }}>
                  {c.slice(5)}
                </th>
              ))}
              <th style={{ color: '#7d8590', paddingLeft: 12 }}>合计</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((tag) => {
              const rowTotal = cols.reduce(
                (acc, c) => acc + (cellByKey.get(`${tag}|${c}`) ?? 0),
                0,
              )
              return (
                <tr key={tag}>
                  <td style={{ paddingRight: 12, color: '#e6edf3', fontFamily: 'monospace' }}>
                    {tag}
                  </td>
                  {cols.map((c) => {
                    const count = cellByKey.get(`${tag}|${c}`) ?? 0
                    return (
                      <td
                        key={c}
                        title={`${tag} · ${c} · ${count}`}
                        style={{
                          width: 36, height: 24, textAlign: 'center',
                          background: colorFor(count, max),
                          borderRadius: 3,
                          color: count > 0 ? '#fff' : 'transparent',
                        }}
                      >{count || ''}</td>
                    )
                  })}
                  <td style={{ paddingLeft: 12, color: '#7d8590' }}>{rowTotal}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
