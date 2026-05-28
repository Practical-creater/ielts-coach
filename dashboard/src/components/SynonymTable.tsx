import { useMemo, useState } from 'react'
import { FixedSizeList as List } from 'react-window'
import type { SynonymRecord } from '../schemas'
import { Card, EmptyState } from './TrendChart'

export default function SynonymTable({ rows }: { rows: SynonymRecord[] }) {
  const [q, setQ] = useState('')
  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    if (!needle) return rows
    return rows.filter(
      (r) => r.source.toLowerCase().includes(needle) || r.target.toLowerCase().includes(needle),
    )
  }, [q, rows])

  if (rows.length === 0) {
    return <EmptyState label="同义替换库" hint="归档第一篇作文/阅读后会出现" />
  }

  return (
    <Card title={`同义替换库（${rows.length}）`}>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="搜索源词或替换词..."
        style={{
          width: '100%', padding: '6px 10px', marginBottom: 8,
          background: '#0f1419', color: '#e6edf3',
          border: '1px solid #30363d', borderRadius: 4,
        }}
      />
      <div style={{ color: '#7d8590', fontSize: 12, marginBottom: 6 }}>
        显示 {filtered.length} / {rows.length}
      </div>
      <List
        height={320}
        itemCount={filtered.length}
        itemSize={36}
        width="100%"
      >
        {({ index, style }) => {
          const r = filtered[index]
          return (
            <div style={{ ...style, display: 'flex', alignItems: 'center', gap: 12,
                          borderBottom: '1px solid #21262d', padding: '0 8px',
                          fontFamily: 'monospace', fontSize: 13 }}>
              <span style={{ color: '#7d8590', width: 90 }}>{r.first_seen}</span>
              <span style={{ width: 60, color: '#7d8590', fontSize: 10 }}>{r.subject}</span>
              <span style={{ flex: 1 }}>{r.source}</span>
              <span style={{ color: '#7d8590' }}>→</span>
              <span style={{ flex: 1, color: '#3fb950' }}>{r.target}</span>
              <span style={{ color: '#7d8590', fontSize: 10 }}>×{r.seen_count}</span>
            </div>
          )
        }}
      </List>
    </Card>
  )
}
