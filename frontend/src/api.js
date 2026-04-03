const BASE = '/api'

function todayStr() {
  const d = new Date()
  const dd = String(d.getDate()).padStart(2, '0')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const yyyy = d.getFullYear()
  return `${dd}${mm}${yyyy}`
}

export async function fetchProgramme(jour = null) {
  const j = jour || todayStr()
  const res = await fetch(`${BASE}/programme?jour=${j}`)
  if (!res.ok) throw new Error(`Erreur ${res.status}`)
  return res.json()
}

export async function fetchCourse(reunion, courseNum, jour = null) {
  const j = jour || todayStr()
  const res = await fetch(`${BASE}/course/${reunion}/${courseNum}?jour=${j}`)
  if (!res.ok) throw new Error(`Erreur ${res.status}`)
  return res.json()
}

export async function runScrape() {
  const res = await fetch(`${BASE}/scrape`)
  if (!res.ok) throw new Error(`Erreur ${res.status}`)
  return res.json()
}
