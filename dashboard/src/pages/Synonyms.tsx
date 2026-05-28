import type { AllData } from '../App'
import SynonymTable from '../components/SynonymTable'

export default function Synonyms({ data }: { data: AllData }) {
  return <SynonymTable rows={data.synonyms} />
}
