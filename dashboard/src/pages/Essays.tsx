import type { AllData } from '../App'
import { Card } from '../components/TrendChart'

export default function Essays({ data }: { data: AllData }) {
  if (data.essays.length === 0) {
    return <Card title="作文">还没有归档作文。批改一篇 → 自动出现在这里。</Card>
  }
  return (
    <Card title={`所有作文（${data.essays.length}）`}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 12 }}>
        {data.essays.slice().reverse().map((e) => (
          <div key={e.essay_id} style={{
            border: '1px solid #21262d', borderRadius: 8, padding: 12,
            background: '#0f1419',
          }}>
            <div style={{ color: '#7d8590', fontSize: 11, fontFamily: 'monospace', marginBottom: 4 }}>
              {e.essay_id} · {e.date}
            </div>
            <div style={{ marginBottom: 8, fontWeight: 600 }}>
              {e.task_type} · {e.module}
            </div>
            <div style={{ color: '#e6edf3', fontSize: 13, marginBottom: 8 }}>
              {e.prompt_title}
            </div>
            <div style={{ fontSize: 12, display: 'flex', gap: 8, color: '#7d8590' }}>
              <span>总 <b style={{ color: '#58a6ff' }}>{e.band_overall}</b></span>
              <span>TR {e.band_tr}</span>
              <span>CC {e.band_cc}</span>
              <span>LR {e.band_lr}</span>
              <span>GRA {e.band_gra}</span>
            </div>
            {e.error_tags.length > 0 && (
              <div style={{ marginTop: 8, display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {e.error_tags.map((t) => (
                  <span key={t} style={{
                    fontSize: 10, fontFamily: 'monospace',
                    background: '#21262d', padding: '2px 6px', borderRadius: 3,
                    color: '#f85149',
                  }}>{t}</span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </Card>
  )
}
