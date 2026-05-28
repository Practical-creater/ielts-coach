import type { ErrorEvent } from '../schemas'
import { topErrors } from '../lib/compute'
import { Card, EmptyState } from './TrendChart'

export default function ErrorNotebook({ events }: { events: ErrorEvent[] }) {
  if (events.length === 0) {
    return <EmptyState label="高频错误 Top 10" hint="错题归档后会出现" />
  }
  const top = topErrors(events, 10)
  const max = top[0]?.count ?? 1
  return (
    <Card title="高频错误 Top 10（全部时间）">
      <table style={{ width: '100%', fontSize: 13 }}>
        <tbody>
          {top.map((t) => (
            <tr key={t.tag}>
              <td style={{ fontFamily: 'monospace', padding: '4px 0', width: 220 }}>{t.tag}</td>
              <td>
                <div style={{
                  width: `${(t.count / max) * 100}%`,
                  background: '#f85149',
                  height: 6,
                  borderRadius: 3,
                }} />
              </td>
              <td style={{ paddingLeft: 8, color: '#7d8590', width: 30, textAlign: 'right' }}>{t.count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  )
}
