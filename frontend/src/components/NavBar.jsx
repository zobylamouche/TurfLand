import { Link, useLocation } from 'react-router-dom'

export default function NavBar() {
  const loc = useLocation()
  const active = (path) => loc.pathname === path

  return (
    <header className="sticky top-0 z-50 bg-turf-dark/95 backdrop-blur border-b border-turf-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center gap-6">
        <Link to="/" className="flex items-center gap-2 shrink-0">
          <span className="text-xl">🏇</span>
          <span className="text-turf-gold font-bold text-lg tracking-wide">Turfland</span>
        </Link>

        <nav className="flex items-center gap-1 text-sm">
          <NavLink to="/" label="Programme" active={active('/')} />
          <NavLink to="/stats" label="Statistiques" active={active('/stats')} />
        </nav>

        <div className="ml-auto text-sm text-gray-400 hidden sm:block">
          {new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })}
        </div>
      </div>
    </header>
  )
}

function NavLink({ to, label, active }) {
  return (
    <Link to={to}
      className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${
        active ? 'bg-turf-card text-white font-medium' : 'text-gray-400 hover:text-white'
      }`}>
      {label}
    </Link>
  )
}
