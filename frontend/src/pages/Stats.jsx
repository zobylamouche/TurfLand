import { useState, useEffect } from 'react'

const TYPE_LABELS = { QUINTE_PLUS: 'Quinté+', QUARTE_PLUS: 'Quarté+', TIERCE: 'Tiercé' }
const TYPE_COLORS = { QUINTE_PLUS: 'text-purple-400', QUARTE_PLUS: 'text-blue-400', TIERCE: 'text-green-400' }

const GAIN_COLORS = {
  ORDRE:    { bg: 'bg-yellow-500/20 border-yellow-500/40', text: 'text-yellow-400', label: '🏆 Ordre' },
  DESORDRE: { bg: 'bg-blue-500/20 border-blue-500/40',    text: 'text-blue-400',   label: '✅ Désordre' },
  BONUS4:   { bg: 'bg-green-500/20 border-green-500/40',  text: 'text-green-400',  label: '🎯 Bonus 4' },
  BONUS3:   { bg: 'bg-teal-500/20 border-teal-500/40',    text: 'text-teal-400',   label: '🎯 Bonus 3' },
  RIEN:     { bg: 'bg-turf-border/30 border-turf-border', text: 'text-gray-500',   label: '— Rien' },
}

export default function Stats() {
  const [stats, setStats] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [filterType, setFilterType] = useState('all')

  useEffect(() => {
    Promise.all([
      fetch('/api/stats').then(r => r.json()),
      fetch('/api/history?limit=100').then(r => r.json()),
    ]).then(([s, h]) => {
      setStats(s)
      setHistory(h.courses || [])
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return <Loader />

  const filtered = filterType === 'all' ? history : history.filter(c => c.type_pari === filterType)
  const global = stats?.global || {}
  const roi = global.mise_totale > 0
    ? (((global.gain_total || 0) - global.mise_totale) / global.mise_totale * 100).toFixed(1)
    : 0

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Statistiques</h1>
        <p className="text-gray-400 text-sm mt-1">
          Performances de nos prédictions sur {stats?.total || 0} course{stats?.total > 1 ? 's' : ''} enregistrée{stats?.total > 1 ? 's' : ''}
        </p>
      </div>

      {stats?.total === 0 ? (
        <EmptyState />
      ) : (
        <>
          {/* KPI globaux */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <KpiCard label="Courses analysées" value={stats.total} />
            <KpiCard
              label="Taux de réussite"
              value={`${global.nb > 0 ? ((global.nb_gagnant / global.nb) * 100).toFixed(1) : 0}%`}
              sub={`${global.nb_gagnant || 0} gagnantes`}
              color="text-green-400"
            />
            <KpiCard
              label="Gain total net"
              value={formatGains((global.gain_total || 0) - (global.mise_totale || 0))}
              sub={`Misé : ${formatGains(global.mise_totale || 0)}`}
              color={(global.gain_total || 0) >= (global.mise_totale || 0) ? 'text-green-400' : 'text-red-400'}
            />
            <KpiCard
              label="ROI"
              value={`${roi}%`}
              sub="Retour sur investissement"
              color={Number(roi) >= 0 ? 'text-green-400' : 'text-red-400'}
            />
          </div>

          {/* Stats par type de pari */}
          {stats.par_type && Object.keys(stats.par_type).length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
              {Object.entries(stats.par_type).map(([type, s]) => (
                <TypeCard key={type} type={type} stats={s} />
              ))}
            </div>
          )}

          {/* Meilleur gain */}
          {stats.meilleur_gain && (
            <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-xl p-4 mb-6 flex items-center gap-4">
              <span className="text-3xl">🏆</span>
              <div>
                <p className="text-yellow-400 font-semibold text-sm">Meilleur gain</p>
                <p className="text-white font-bold">{stats.meilleur_gain.libelle}</p>
                <p className="text-gray-400 text-xs">{formatDate(stats.meilleur_gain.date)} · {GAIN_COLORS[stats.meilleur_gain.type_gain]?.label}</p>
              </div>
              <p className="ml-auto text-2xl font-bold text-yellow-400">{formatGains(stats.meilleur_gain.gain_realise)}</p>
            </div>
          )}

          {/* Historique */}
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h2 className="text-lg font-semibold text-white">Historique</h2>
              <div className="flex gap-2">
                {['all', 'QUINTE_PLUS', 'QUARTE_PLUS', 'TIERCE'].map(f => (
                  <button key={f} onClick={() => setFilterType(f)}
                    className={`px-3 py-1 rounded-full text-xs font-medium transition-colors ${
                      filterType === f ? 'bg-turf-gold text-turf-dark' : 'bg-turf-card text-gray-400 border border-turf-border'}`}>
                    {f === 'all' ? 'Tous' : TYPE_LABELS[f]}
                  </button>
                ))}
              </div>
            </div>

            <div className="bg-turf-card border border-turf-border rounded-xl overflow-hidden">
              {/* Header table */}
              <div className="hidden md:grid grid-cols-12 gap-4 px-4 py-2 text-xs font-semibold text-gray-500 uppercase tracking-wider border-b border-turf-border">
                <span className="col-span-1">Date</span>
                <span className="col-span-3">Course</span>
                <span className="col-span-1">Type</span>
                <span className="col-span-2">Prédiction</span>
                <span className="col-span-2">Arrivée</span>
                <span className="col-span-1 text-center">Communs</span>
                <span className="col-span-1">Résultat</span>
                <span className="col-span-1 text-right">Gain</span>
              </div>

              {filtered.length === 0 ? (
                <p className="text-gray-500 text-sm text-center py-8">Aucune course enregistrée pour ce filtre</p>
              ) : (
                <div className="divide-y divide-turf-border/50">
                  {filtered.map(c => <HistoryRow key={c.id} course={c} />)}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

/* ─── History Row ─── */
function HistoryRow({ course: c }) {
  const pred = tryParse(c.prediction_json || c.prediction)
  const arrivee = tryParse(c.arrivee_json || c.arrivee)
  const gain = GAIN_COLORS[c.type_gain] || GAIN_COLORS.RIEN
  const isWin = c.type_gain !== 'RIEN'

  return (
    <div className={`px-4 py-3 ${isWin ? 'bg-green-500/5' : ''}`}>
      {/* Mobile */}
      <div className="md:hidden flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-white text-sm font-semibold">{c.libelle}</p>
            <p className="text-gray-500 text-xs">{formatDate(c.date)} · {TYPE_LABELS[c.type_pari] || c.type_pari}</p>
          </div>
          <div className="text-right">
            <p className={`text-sm font-bold ${isWin ? 'text-green-400' : 'text-gray-600'}`}>
              {isWin ? `+${formatGains(c.gain_realise)}` : '—'}
            </p>
            <span className={`text-xs px-2 py-0.5 rounded-full border ${gain.bg} ${gain.text}`}>{gain.label}</span>
          </div>
        </div>
        <div className="flex gap-4 text-xs text-gray-400">
          <span>Pred : <Nums nums={pred?.slice(0,5)} /></span>
          <span>Arrivée : <Nums nums={arrivee?.slice(0,5)} /></span>
          <span>{c.chevaux_communs} communs</span>
        </div>
      </div>

      {/* Desktop */}
      <div className="hidden md:grid grid-cols-12 gap-4 items-center text-sm">
        <span className="col-span-1 text-gray-500 text-xs">{formatDate(c.date)}</span>
        <div className="col-span-3">
          <p className="text-white font-medium truncate">{c.libelle}</p>
          <p className="text-gray-500 text-xs truncate">{c.hippodrome?.replace('HIPPODROME ', '').replace('DE ', '')}</p>
        </div>
        <span className={`col-span-1 text-xs font-semibold ${TYPE_COLORS[c.type_pari] || 'text-gray-400'}`}>
          {TYPE_LABELS[c.type_pari]}
        </span>
        <span className="col-span-2 text-xs"><Nums nums={pred?.slice(0,5)} /></span>
        <span className="col-span-2 text-xs"><Nums nums={arrivee?.slice(0,5)} /></span>
        <span className="col-span-1 text-center">
          <span className={`font-bold ${c.chevaux_communs >= 3 ? 'text-green-400' : 'text-gray-500'}`}>
            {c.chevaux_communs}
          </span>
        </span>
        <span className={`col-span-1 text-xs px-2 py-0.5 rounded-full border inline-flex items-center justify-center ${gain.bg} ${gain.text}`}>
          {gain.label}
        </span>
        <span className={`col-span-1 text-right font-bold ${isWin ? 'text-green-400' : 'text-gray-600'}`}>
          {isWin ? `+${formatGains(c.gain_realise)}` : '—'}
        </span>
      </div>
    </div>
  )
}

/* ─── Composants ─── */
function KpiCard({ label, value, sub, color }) {
  return (
    <div className="bg-turf-card border border-turf-border rounded-xl p-4">
      <p className="text-xs text-gray-500 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color || 'text-white'}`}>{value}</p>
      {sub && <p className="text-xs text-gray-500 mt-1">{sub}</p>}
    </div>
  )
}

function TypeCard({ type, stats: s }) {
  const taux = s.nb > 0 ? ((s.nb_gagnant / s.nb) * 100).toFixed(0) : 0
  const roi = s.mise_totale > 0 ? (((s.gain_total || 0) - s.mise_totale) / s.mise_totale * 100).toFixed(1) : 0

  return (
    <div className="bg-turf-card border border-turf-border rounded-xl p-4">
      <div className="flex items-center justify-between mb-3">
        <p className={`font-bold text-sm ${TYPE_COLORS[type] || 'text-white'}`}>{TYPE_LABELS[type]}</p>
        <p className="text-gray-500 text-xs">{s.nb} courses</p>
      </div>
      <div className="grid grid-cols-2 gap-2 text-sm">
        <div>
          <p className="text-xs text-gray-500">Taux réussite</p>
          <p className={`font-bold ${Number(taux) > 0 ? 'text-green-400' : 'text-gray-400'}`}>{taux}%</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">ROI</p>
          <p className={`font-bold ${Number(roi) >= 0 ? 'text-green-400' : 'text-red-400'}`}>{roi}%</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">Gain total</p>
          <p className={`font-bold text-sm ${(s.gain_total||0) > 0 ? 'text-green-400' : 'text-gray-500'}`}>
            {formatGains(s.gain_total || 0)}
          </p>
        </div>
        <div>
          <p className="text-xs text-gray-500">Moy. communs</p>
          <p className="text-white font-bold">{Number(s.moy_chevaux_communs || 0).toFixed(1)}</p>
        </div>
      </div>
      <div className="mt-3 flex gap-1 flex-wrap">
        {s.nb_ordre > 0 && <Tag label={`${s.nb_ordre} ordre`} color="text-yellow-400 bg-yellow-500/10 border-yellow-500/30" />}
        {s.nb_desordre > 0 && <Tag label={`${s.nb_desordre} désordre`} color="text-blue-400 bg-blue-500/10 border-blue-500/30" />}
        {s.nb_bonus > 0 && <Tag label={`${s.nb_bonus} bonus`} color="text-teal-400 bg-teal-500/10 border-teal-500/30" />}
      </div>
    </div>
  )
}

function Tag({ label, color }) {
  return <span className={`text-xs px-2 py-0.5 rounded-full border ${color}`}>{label}</span>
}

function Nums({ nums }) {
  if (!nums?.length) return <span className="text-gray-600">—</span>
  return (
    <span className="flex gap-0.5 flex-wrap">
      {nums.map((n, i) => (
        <span key={i} className={`w-5 h-5 rounded-full text-xs font-bold inline-flex items-center justify-center
          ${i === 0 ? 'bg-yellow-500/30 text-yellow-400' : 'bg-turf-border text-gray-400'}`}>
          {n}
        </span>
      ))}
    </span>
  )
}

function EmptyState() {
  return (
    <div className="text-center py-20 text-gray-500">
      <p className="text-5xl mb-4">📊</p>
      <p className="text-lg font-medium text-gray-400">Pas encore de données</p>
      <p className="text-sm mt-2 max-w-sm mx-auto">
        Les résultats s'enregistrent automatiquement quand tu consultes une course terminée.
        Reviens demain après le Quinté du soir !
      </p>
    </div>
  )
}

function Loader() {
  return (
    <div className="flex justify-center items-center h-64">
      <div className="w-8 h-8 border-2 border-turf-gold border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

function formatDate(str) {
  if (!str || str.length !== 8) return str || ''
  return `${str.slice(0, 2)}/${str.slice(2, 4)}`
}

function formatGains(n) {
  if (!n && n !== 0) return '—'
  return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 2 }).format(n)
}

function tryParse(v) {
  if (Array.isArray(v)) return v
  try { return JSON.parse(v) } catch { return [] }
}
