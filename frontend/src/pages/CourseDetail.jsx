import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { fetchCourse } from '../api'
import BadgePari from '../components/BadgePari'
import ConfidenceBar from '../components/ConfidenceBar'
import Musique from '../components/Musique'

export default function CourseDetail() {
  const { reunion, num } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [tab, setTab] = useState('pronostics')
  const [selected, setSelected] = useState(null) // cheval sélectionné pour le panneau détail

  useEffect(() => {
    fetchCourse(Number(reunion), Number(num))
      .then(d => { setData(d); setSelected(null) })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [reunion, num])

  if (loading) return <Loader />
  if (error) return <ErrorMsg msg={error} />

  const { race, participants, predictions } = data
  const partants = participants.filter(p => p.statut !== 'NON_PARTANT')
  const nonPartants = participants.filter(p => p.statut === 'NON_PARTANT')

  const sorted = tab === 'pronostics'
    ? [...partants].sort((a, b) => b.confidence - a.confidence)
    : [...partants].sort((a, b) => a.num_pmu - b.num_pmu)

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6">

      {/* Breadcrumb */}
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-gray-400 hover:text-turf-gold transition-colors mb-5">
        ← Programme
      </Link>

      {/* Race header */}
      <div className="bg-turf-card border border-turf-border rounded-xl p-5 mb-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h1 className="text-xl font-bold text-white">{race.libelle}</h1>
              <BadgePari type={race.type_pari} />
            </div>
            <p className="text-gray-400 text-sm">{race.hippodrome}</p>
          </div>
          <div className="flex gap-6 text-sm text-right">
            {race.heure_depart && <Stat label="Départ" value={race.heure_depart} />}
            {race.distance && <Stat label="Distance" value={`${race.distance} m`} />}
            {race.discipline && <Stat label="Discipline" value={race.discipline.replace(/_/g, ' ')} />}
          </div>
        </div>

        {predictions?.nb_sources > 0 && (
          <div className="mt-4 pt-4 border-t border-turf-border/50 flex flex-wrap gap-1.5">
            <span className="text-xs text-gray-500 self-center mr-1">{predictions.nb_sources} sources :</span>
            {predictions.sources?.slice(0, 12).map(s => (
              <span key={s} className="text-xs bg-turf-dark px-2 py-0.5 rounded-full text-gray-400 border border-turf-border/50">{s}</span>
            ))}
            {predictions.nb_sources > 12 && (
              <span className="text-xs text-gray-600 self-center">+{predictions.nb_sources - 12}</span>
            )}
          </div>
        )}
      </div>

      {/* Layout principal */}
      <div className="flex flex-col lg:flex-row gap-6">

        {/* Colonne gauche : liste des chevaux */}
        <div className="flex-1 min-w-0">
          {/* Tabs */}
          <div className="flex gap-1 mb-4 bg-turf-card rounded-xl p-1 border border-turf-border">
            {[
              { key: 'pronostics', label: 'Pronostics' },
              { key: 'partants',   label: `Partants (${partants.length})` },
            ].map(t => (
              <button key={t.key} onClick={() => setTab(t.key)}
                className={`flex-1 py-2 text-sm font-medium rounded-lg transition-colors ${
                  tab === t.key ? 'bg-turf-gold text-turf-dark' : 'text-gray-400 hover:text-white'}`}>
                {t.label}
              </button>
            ))}
          </div>

          {/* Liste chevaux */}
          <div className="flex flex-col gap-2">
            {sorted.map((p, i) => (
              <HorseRow
                key={p.num_pmu}
                horse={p}
                rank={tab === 'pronostics' ? i + 1 : null}
                showConfidence={tab === 'pronostics'}
                isSelected={selected?.num_pmu === p.num_pmu}
                onClick={() => setSelected(selected?.num_pmu === p.num_pmu ? null : p)}
              />
            ))}
            {nonPartants.length > 0 && (
              <p className="text-gray-600 text-xs text-center pt-2">
                Non-partants : {nonPartants.map(p => `N°${p.num_pmu} ${p.nom}`).join(', ')}
              </p>
            )}
          </div>
        </div>

        {/* Colonne droite : panneau détail + sources */}
        <aside className="lg:w-80 shrink-0 flex flex-col gap-4">

          {/* Panneau détail cheval (desktop sticky) */}
          <div className="lg:sticky lg:top-20 flex flex-col gap-4">

            {selected ? (
              <HorseDetailPanel horse={selected} onClose={() => setSelected(null)} />
            ) : (
              <div className="hidden lg:flex flex-col items-center justify-center h-48 bg-turf-card border border-turf-border/50 rounded-xl text-gray-600 text-sm gap-2">
                <span className="text-3xl">🏇</span>
                Cliquez sur un cheval<br />pour voir ses stats
              </div>
            )}

            {/* Sources brutes */}
            {predictions?.raw && Object.keys(predictions.raw).length > 0 && (
              <SourcesPanel raw={predictions.raw} />
            )}
          </div>
        </aside>
      </div>

      {/* Panneau mobile (en bas) */}
      {selected && (
        <div className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-turf-dark border-t border-turf-border shadow-2xl">
          <HorseDetailPanel horse={selected} onClose={() => setSelected(null)} mobile />
        </div>
      )}
    </div>
  )
}

/* ─── Horse Row ─── */
function HorseRow({ horse: p, rank, showConfidence, isSelected, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`w-full text-left bg-turf-card border rounded-xl px-4 py-3 flex items-center gap-4 transition-all hover:border-turf-gold/40
        ${isSelected ? 'border-turf-gold ring-1 ring-turf-gold/30' : 'border-turf-border'}
        ${!p.dans_pronostics && showConfidence ? 'opacity-50' : ''}`}
    >
      {/* Badge numéro */}
      <div className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold shrink-0
        ${rank === 1 ? 'bg-yellow-500 text-black' :
          rank === 2 ? 'bg-gray-400 text-black' :
          rank === 3 ? 'bg-amber-700 text-white' :
          'bg-turf-border text-white'}`}>
        {p.num_pmu}
      </div>

      {/* Nom + driver + barre */}
      <div className="flex-1 min-w-0">
        <p className="text-white text-sm font-semibold truncate">{p.nom}</p>
        <p className="text-gray-400 text-xs truncate">{p.driver || '—'}</p>
        {showConfidence && p.dans_pronostics && (
          <div className="mt-1.5">
            <ConfidenceBar value={p.confidence} />
          </div>
        )}
      </div>

      {/* Cote + favori */}
      <div className="text-right shrink-0">
        {p.cote && <p className="text-turf-gold font-bold text-sm">{p.cote}</p>}
        {p.favori && <p className="text-yellow-400 text-xs">Favori</p>}
        {showConfidence && p.dans_pronostics && (
          <p className="text-gray-500 text-xs">{p.nb_sources} src</p>
        )}
      </div>
    </button>
  )
}

/* ─── Horse Detail Panel ─── */
function HorseDetailPanel({ horse: p, onClose, mobile }) {
  const tauxV = p.nb_courses > 0 ? ((p.nb_victoires / p.nb_courses) * 100).toFixed(0) : 0

  return (
    <div className={`bg-turf-card border border-turf-gold/40 rounded-xl overflow-hidden ${mobile ? 'max-h-[60vh] overflow-y-auto' : ''}`}>
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-turf-border bg-turf-gold/10">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-turf-gold/20 border border-turf-gold/40 flex items-center justify-center text-sm font-bold text-turf-gold">
            {p.num_pmu}
          </div>
          <div>
            <p className="text-white font-semibold text-sm">{p.nom}</p>
            <p className="text-gray-400 text-xs">{p.driver || '—'}</p>
          </div>
        </div>
        <button onClick={onClose} className="text-gray-500 hover:text-white text-lg leading-none px-1">×</button>
      </div>

      {/* Stats grid */}
      <div className="p-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm">
        <StatRow label="Musique" value={<Musique value={p.musique} />} />
        <StatRow label="Entraîneur" value={p.entraineur || '—'} />
        <StatRow label="Propriétaire" value={p.proprietaire || '—'} />
        <StatRow label="Cote PMU" value={<span className="text-turf-gold font-bold">{p.cote ?? '—'}</span>} />
        <StatRow label="Courses" value={`${p.nb_courses} disputées`} />
        <StatRow label="Victoires" value={`${p.nb_victoires} (${tauxV}%)`} />
        <StatRow label="Places (2e/3e)" value={`${p.nb_places}`} />
        <StatRow label="Gains carrière" value={formatGains(p.gains_carriere)} />
        <StatRow label="Gains 2026" value={formatGains(p.gains_annee)} />
        {p.oeilleres && p.oeilleres !== 'SANS_OEILLERES' && (
          <StatRow label="Oeillères" value={p.oeilleres.replace(/_/g, ' ')} />
        )}
        {p.deferre && p.deferre !== 'SANS_FERRURE' && (
          <StatRow label="Déferré" value={p.deferre.replace(/_/g, ' ')} />
        )}
        {p.dans_pronostics && (
          <>
            <StatRow label="Confiance" value={<span className="text-green-400 font-bold">{p.confidence}%</span>} />
            <StatRow label="Rang moyen" value={`${p.rang_moyen} / ${p.nb_sources} sources`} />
          </>
        )}
      </div>
    </div>
  )
}

/* ─── Sources Panel ─── */
function SourcesPanel({ raw }) {
  const [open, setOpen] = useState(false)
  const sources = Object.entries(raw)

  return (
    <div className="bg-turf-card border border-turf-border rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-3 text-sm font-semibold text-gray-300 hover:text-white transition-colors">
        <span>Sources brutes ({sources.length})</span>
        <span className="text-gray-500">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="border-t border-turf-border divide-y divide-turf-border/50 max-h-80 overflow-y-auto">
          {sources.map(([src, nums]) => (
            <div key={src} className="px-4 py-2.5 flex items-center gap-3">
              <p className="text-xs text-gray-400 w-28 shrink-0 truncate" title={src}>{src}</p>
              <div className="flex flex-wrap gap-1">
                {nums.map((n, i) => (
                  <span key={i}
                    className={`w-6 h-6 rounded-full text-xs font-bold flex items-center justify-center
                      ${i === 0 ? 'bg-yellow-500 text-black' :
                        i === 1 ? 'bg-gray-500 text-white' :
                        i === 2 ? 'bg-amber-700 text-white' :
                        'bg-turf-border text-gray-300'}`}>
                    {n}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

/* ─── Helpers ─── */
function Stat({ label, value }) {
  return (
    <div>
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-sm font-semibold text-white">{value}</p>
    </div>
  )
}

function StatRow({ label, value }) {
  return (
    <div>
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-sm text-gray-200">{value}</p>
    </div>
  )
}

function formatGains(n) {
  if (!n) return '—'
  return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 }).format(n)
}

function Loader() {
  return (
    <div className="flex justify-center items-center h-64">
      <div className="w-8 h-8 border-2 border-turf-gold border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

function ErrorMsg({ msg }) {
  return (
    <div className="max-w-7xl mx-auto px-6 py-16 text-center">
      <p className="text-red-400 font-medium">Erreur : {msg}</p>
    </div>
  )
}
