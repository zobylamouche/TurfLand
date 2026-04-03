const COLORS = {
  QUINTE_PLUS: 'bg-purple-700 text-purple-100',
  QUARTE_PLUS: 'bg-blue-700 text-blue-100',
  TIERCE: 'bg-green-700 text-green-100',
}
const LABELS = {
  QUINTE_PLUS: 'Quinté+',
  QUARTE_PLUS: 'Quarté+',
  TIERCE: 'Tiercé',
}

export default function BadgePari({ type }) {
  if (!type) return null
  return (
    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${COLORS[type] || 'bg-gray-600'}`}>
      {LABELS[type] || type}
    </span>
  )
}
