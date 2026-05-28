import type { AllData } from '../App'
import TopBar from '../components/TopBar'
import TrendChart from '../components/TrendChart'
import RadarChart from '../components/RadarChart'
import ErrorHeatmap from '../components/ErrorHeatmap'
import VocabDueCards from '../components/VocabDueCards'
import ErrorNotebook from '../components/ErrorNotebook'

export default function Dashboard({ data }: { data: AllData }) {
  return (
    <>
      <TopBar data={data} />
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 16 }}>
        <div>
          <TrendChart snapshots={data.snapshots} />
          <ErrorHeatmap events={data.errors} />
        </div>
        <div>
          <RadarChart cfg={data.config} snapshots={data.snapshots} />
          <VocabDueCards cards={data.vocab} />
          <ErrorNotebook events={data.errors} />
        </div>
      </div>
    </>
  )
}
