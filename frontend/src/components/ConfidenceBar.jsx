export default function ConfidenceBar({ value, max = 100 }) {
  const pct = Math.min(100, Math.round((value / max) * 100))
  const color =
    pct >= 60 ? 'bg-green-500' :
    pct >= 35 ? 'bg-yellow-500' :
    'bg-red-500'

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-turf-border rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-400 w-8 text-right">{value}%</span>
    </div>
  )
}
