import type { AllData } from '../App'
import ErrorHeatmap from '../components/ErrorHeatmap'
import ErrorNotebook from '../components/ErrorNotebook'

export default function Errors({ data }: { data: AllData }) {
  return (
    <>
      <ErrorHeatmap events={data.errors} />
      <ErrorNotebook events={data.errors} />
    </>
  )
}
