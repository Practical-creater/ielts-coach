import { useEffect, useState } from 'react'
import { Link, Route, Routes } from 'react-router-dom'
import {
  loadConfig, loadEssays, loadErrorEvents, loadListenings,
  loadReadings, loadSnapshots, loadSpeakings, loadSynonyms, loadVocabCards,
} from './lib/dataLoader'
import type {
  DailySnapshot, ErrorEvent, EssayMeta, IeltsConfig,
  ListeningSession, ReadingSession, SpeakingSession,
  SynonymRecord, VocabCard,
} from './schemas'
import Dashboard from './pages/Dashboard'
import Essays from './pages/Essays'
import Synonyms from './pages/Synonyms'
import Errors from './pages/Errors'
import Vocab from './pages/Vocab'

export interface AllData {
  config: IeltsConfig | undefined
  snapshots: DailySnapshot[]
  essays: EssayMeta[]
  readings: ReadingSession[]
  listenings: ListeningSession[]
  speakings: SpeakingSession[]
  errors: ErrorEvent[]
  synonyms: SynonymRecord[]
  vocab: VocabCard[]
  warnings: string[]
  loading: boolean
}

export default function App() {
  const [data, setData] = useState<AllData>({
    config: undefined, snapshots: [], essays: [], readings: [], listenings: [],
    speakings: [], errors: [], synonyms: [], vocab: [], warnings: [], loading: true,
  })

  useEffect(() => {
    (async () => {
      const [cfg, snaps, ess, reads, lists, speaks, errs, syns, voc] = await Promise.all([
        loadConfig(), loadSnapshots(), loadEssays(), loadReadings(),
        loadListenings(), loadSpeakings(), loadErrorEvents(), loadSynonyms(),
        loadVocabCards(),
      ])
      const warnings = [
        ...cfg.warnings, ...snaps.warnings, ...ess.warnings, ...reads.warnings,
        ...lists.warnings, ...speaks.warnings, ...errs.warnings,
        ...syns.warnings, ...voc.warnings,
      ]
      setData({
        config: cfg.items[0],
        snapshots: snaps.items,
        essays: ess.items,
        readings: reads.items,
        listenings: lists.items,
        speakings: speaks.items,
        errors: errs.items,
        synonyms: syns.items,
        vocab: voc.items,
        warnings,
        loading: false,
      })
    })()
  }, [])

  if (data.loading) {
    return <div style={{ padding: 40, color: '#7d8590' }}>Loading ~/.ielts/ ...</div>
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <nav style={{
        borderBottom: '1px solid #21262d',
        padding: '12px 24px',
        display: 'flex', gap: 24, alignItems: 'center',
      }}>
        <strong style={{ marginRight: 24 }}>📚 IELTS Dashboard</strong>
        <NavLink to="/">Overview</NavLink>
        <NavLink to="/essays">Essays ({data.essays.length})</NavLink>
        <NavLink to="/synonyms">Synonyms ({data.synonyms.length})</NavLink>
        <NavLink to="/errors">Errors ({data.errors.length})</NavLink>
        <NavLink to="/vocab">Vocab ({data.vocab.length})</NavLink>
        {data.warnings.length > 0 && (
          <span style={{
            marginLeft: 'auto', color: '#d29922', fontSize: 12,
            cursor: 'help',
          }} title={data.warnings.slice(0, 10).join('\n')}>
            ⚠️ {data.warnings.length} 条数据格式异常
          </span>
        )}
      </nav>
      <main style={{ padding: 24, flex: 1 }}>
        <Routes>
          <Route path="/" element={<Dashboard data={data} />} />
          <Route path="/essays" element={<Essays data={data} />} />
          <Route path="/synonyms" element={<Synonyms data={data} />} />
          <Route path="/errors" element={<Errors data={data} />} />
          <Route path="/vocab" element={<Vocab data={data} />} />
        </Routes>
      </main>
    </div>
  )
}

function NavLink({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <Link to={to} style={{
      color: '#e6edf3',
      padding: '4px 8px',
      borderRadius: 4,
    }}>{children}</Link>
  )
}
