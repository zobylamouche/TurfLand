import { Routes, Route } from 'react-router-dom'
import Programme from './pages/Programme'
import CourseDetail from './pages/CourseDetail'
import Stats from './pages/Stats'
import NavBar from './components/NavBar'

export default function App() {
  return (
    <div className="min-h-screen bg-turf-dark flex flex-col">
      <NavBar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<Programme />} />
          <Route path="/course/:reunion/:num" element={<CourseDetail />} />
          <Route path="/stats" element={<Stats />} />
        </Routes>
      </main>
    </div>
  )
}
