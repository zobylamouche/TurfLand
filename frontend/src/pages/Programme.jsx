import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { fetchProgramme } from '../api'
import BadgePari from '../components/BadgePari'

const DISCIPLINE_ICON = {
  TROT_ATTELE: '🏎',
  TROT_MONTE: '🏇',
  PLAT: '🏁',
  OBSTACLE: '🚧',
}

const FILTRES = [
  { key: 'all',        label: 'Toutes les courses' },
  { key: 'TQQ',        label: 'T/Q/Q uniquement' },
  { key: 'QUINTE_PLUS', label: 'Quinté+' },
  { key: 'QUARTE_PLUS', label: 'Quarté+' },
  { key: 'TIERCE',     label: 'Tiercé' },
]

export default function Programme() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [filtre, setFiltre] = useState('all')

  useEffect(() => {
    fetchProgramme()
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <Loader />
  if (error) return <ErrorMsg msg={error} />

  const courses = data?.courses || []
  const filtered = filtre === 'all' ? courses
    : filtre === 'TQQ' ? courses.filter(c => c.type_pari)
    : courses.filter(c => c.type_pari === filtre)

  const tqq = courses.filter(c => c.type_pari)
  const stats = {
    total: courses.length,
    quinte: courses.filter(c => c.type_pari === 'QUINTE_PLUS').length,
    quarte: courses.filter(c => c.type_pari === 'QUARTE_PLUS').length,
    tierce: courses.filter(c => c.type_pari === 'TIERCE').length,
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6">

      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">
          Programme du {formatDate(data?.date)}
        </h1>
        <p className="text-gray-400 text-sm mt-1">
          {stats.total} courses · {stats.quinte} Quinté+ · {stats.quarte} Quarté+ · {stats.tierce} Tiercé
        </p>
      </div>

      <div className="flex flex-col lg:flex-row gap-6">

        {/* Sidebar filtres — desktop */}
        <aside className="lg:w-56 shrink-0">
          <div className="lg:sticky lg:top-20">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 hidden lg:block">Filtres</p>
            {/* Mobile : boutons horizontaux */}
            <div className="flex gap-2 overflow-x-auto scrollbar-hide pb-1 lg:hidden">
              {FILTRES.map(f => (
                <button key={f.key} onClick={() => setFiltre(f.key)}
                  className={`whitespace-nowrap px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                    filtre === f.key ? 'bg-turf-gold text-turf-dark' : 'bg-turf-card text-gray-300 border border-turf-border'}`}>
                  {f.label}
                </button>
              ))}
            </div>
            {/* Desktop : liste verticale */}
            <nav className="hidden lg:flex flex-col gap-1">
              {FILTRES.map(f => (
                <button key={f.key} onClick={() => setFiltre(f.key)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                    filtre === f.key
                      ? 'bg-turf-gold text-turf-dark font-semibold'
                      : 'text-gray-400 hover:text-white hover:bg-turf-card'}`}>
                  {f.label}
                  <span className="float-right text-xs opacity-60">
                    {f.key === 'all' ? courses.length
                     : f.key === 'TQQ' ? tqq.length
                     : courses.filter(c => c.type_pari === f.key).length}
                  </span>
                </button>
              ))}
            </nav>

            {/* Encart Quinté du jour sur desktop */}
            {tqq.length > 0 && (
              <div className="hidden lg:block mt-6 p-4 bg-turf-card border border-turf-border rounded-xl">
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">À la une</p>
                {tqq.slice(0, 3).map(c => (
                  <Link key={`${c.reunion_num}-${c.course_num}`}
                    to={`/course/${c.reunion_num}/${c.course_num}`}
                    className="flex items-center justify-between py-2 border-b border-turf-border last:border-0 hover:text-turf-gold transition-colors group">
                    <div>
                      <p className="text-xs font-semibold text-white group-hover:text-turf-gold truncate max-w-[130px]">{c.libelle}</p>
                      <p className="text-xs text-gray-500">{c.heure_depart}</p>
                    </div>
                    <BadgePari type={c.type_pari} />
                  </Link>
                ))}
              </div>
            )}
          </div>
        </aside>

        {/* Grille de courses */}
        <div className="flex-1">
          {filtered.length === 0 && (
            <p className="text-gray-400 text-sm text-center py-16">Aucune course trouvée</p>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
            {filtered.map(c => (
              <RaceCard key={`${c.reunion_num}-${c.course_num}`} course={c} />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

function RaceCard({ course: c }) {
  return (
    <Link to={`/course/${c.reunion_num}/${c.course_num}`}
      className={`group bg-turf-card border rounded-xl p-4 flex flex-col gap-3
        hover:border-turf-gold/50 hover:shadow-lg hover:shadow-turf-gold/5
        transition-all active:scale-[0.98]
        ${c.type_pari ? 'border-turf-border' : 'border-turf-border/50 opacity-75'}`}>

      {/* Top row */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-semibold text-white text-sm leading-tight truncate group-hover:text-turf-gold transition-colors">
            {c.libelle}
          </p>
          <p className="text-gray-400 text-xs mt-0.5 flex items-center gap-1">
            <span>{DISCIPLINE_ICON[c.discipline] || '🏇'}</span>
            <span className="truncate">{c.hippodrome.replace('HIPPODROME ', '').replace('DE ', '')}</span>
          </p>
        </div>
        <div className="shrink-0 flex flex-col items-end gap-1">
          {c.type_pari && <BadgePari type={c.type_pari} />}
          <span className="text-sm font-mono text-gray-300">{c.heure_depart}</span>
        </div>
      </div>

      {/* Bottom row */}
      <div className="flex items-center justify-between text-xs text-gray-500 pt-2 border-t border-turf-border/50">
        <span>R{c.reunion_num} · C{c.course_num}</span>
        {c.distance && <span>{c.distance} m</span>}
        <span className={`font-medium ${statusColor(c.statut)}`}>{statusLabel(c.statut)}</span>
      </div>
    </Link>
  )
}

function formatDate(str) {
  if (!str || str.length !== 8) return str
  const d = new Date(`${str.slice(4)}-${str.slice(2,4)}-${str.slice(0,2)}`)
  return d.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
}

function statusLabel(s) {
  const m = { PROGRAMMEE: 'Programmée', DEPART_CONFIRME: 'Confirmé', DEPART_IMMINENT: 'Imminent', EN_COURS: 'En cours', ARRIVEE_DEFINITIVE_COMPLETE: 'Terminée', ROUGE_AUX_PARTANTS: 'En piste' }
  return m[s] || s || ''
}

function statusColor(s) {
  if (s === 'EN_COURS' || s === 'ROUGE_AUX_PARTANTS') return 'text-green-400'
  if (s === 'DEPART_IMMINENT' || s === 'DEPART_CONFIRME') return 'text-yellow-400'
  if (s?.includes('ARRIVEE')) return 'text-gray-500'
  return 'text-gray-400'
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
      <p className="text-4xl mb-4">🏇</p>
      <p className="text-red-400 font-medium">Impossible de charger le programme</p>
      <p className="text-gray-500 text-sm mt-2">{msg}</p>
      <p className="text-gray-600 text-xs mt-4">Vérifiez que le backend tourne sur le port 8080</p>
    </div>
  )
}
