/**
 * Affiche la "musique" d'un cheval (codes résultats de ses dernières courses).
 * ex: "2a1D4" = 2e, arrêté, 1er, Disqualifié, 4e
 */
const COLOR = {
  '1': 'text-yellow-400 font-bold',
  '2': 'text-blue-400',
  '3': 'text-green-400',
  'D': 'text-red-500',
  'A': 'text-orange-400',
  '0': 'text-gray-500',
}

export default function Musique({ value }) {
  if (!value) return <span className="text-gray-500 text-xs">—</span>

  const chars = value.split('')
  return (
    <span className="font-mono text-sm tracking-widest">
      {chars.map((c, i) => (
        <span key={i} className={COLOR[c.toUpperCase()] || 'text-gray-300'}>
          {c}
        </span>
      ))}
    </span>
  )
}
