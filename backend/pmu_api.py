"""
Client pour l'API PMU non-officielle (turfinfo.api.pmu.fr)
Endpoints publics, largement documentés par la communauté turf.
"""
import httpx
from datetime import date, datetime
from typing import Optional

BASE_OFFLINE = "https://offline.turfinfo.api.pmu.fr/rest/client/7"
BASE_ONLINE = "https://online.turfinfo.api.pmu.fr/rest/client/61"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

PARIS_CIBLES = {"TIERCE", "QUARTE_PLUS", "QUINTE_PLUS", "E_SIMPLE_GAGNANT"}
TYPE_LABELS = {
    "TIERCE": "Tiercé",
    "QUARTE_PLUS": "Quarté+",
    "QUINTE_PLUS": "Quinté+",
}


def fmt_date(d: date) -> str:
    return d.strftime("%d%m%Y")


async def get_programme(jour: Optional[date] = None) -> dict:
    """Récupère le programme complet du jour."""
    jour = jour or date.today()
    url = f"{BASE_OFFLINE}/programme/{fmt_date(jour)}"
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        return r.json()


async def get_participants(jour: date, reunion: int, course: int) -> list:
    """Récupère les participants d'une course avec cotes et stats."""
    url = f"{BASE_OFFLINE}/programme/{fmt_date(jour)}/R{reunion}/C{course}/participants"
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
        return data.get("participants", [])


async def get_performances(jour: date, reunion: int, course: int) -> list:
    """Récupère l'historique détaillé des performances par cheval."""
    url = f"{BASE_ONLINE}/programme/{fmt_date(jour)}/R{reunion}/C{course}/performances-detaillees/pretty"
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        try:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            return data.get("participants", [])
        except Exception:
            return []


def parse_race(reunion_num: int, course_raw: dict, jour: date) -> Optional[dict]:
    """Extrait les infos utiles d'une course brute."""
    paris = [p["codePari"] for p in course_raw.get("paris", [])]
    type_pari = None
    for p in ["QUINTE_PLUS", "QUARTE_PLUS", "TIERCE"]:
        if p in paris:
            type_pari = p
            break

    return {
        "date": fmt_date(jour),
        "reunion_num": reunion_num,
        "course_num": course_raw["numOrdre"],
        "libelle": course_raw.get("libelle", ""),
        "distance": course_raw.get("distance"),
        "discipline": course_raw.get("specialite", course_raw.get("discipline")),
        "heure_depart": _ts_to_time(course_raw.get("heureDepart")),
        "type_pari": type_pari,
        "statut": course_raw.get("statut"),
    }


def parse_participant(p: dict) -> dict:
    """Normalise un participant brut en dict propre."""
    gains = p.get("gainsParticipant", {})
    cote = p.get("dernierRapportDirect", {})
    return {
        "num_pmu": p.get("numPmu"),
        "nom": p.get("nom", ""),
        "age": p.get("age"),
        "sexe": p.get("sexe"),
        "robe": p.get("robe"),
        "driver": _nom(p.get("driver") or p.get("jockey")),
        "entraineur": _nom(p.get("entraineur")),
        "proprietaire": _nom(p.get("proprietaire")),
        "nb_courses": p.get("nombreCourses", 0),
        "nb_victoires": p.get("nombreVictoires", 0),
        "nb_places": p.get("nombrePlaces", 0),
        "gains_carriere": gains.get("gainsCarriere", 0),
        "gains_annee": gains.get("gainsAnneeEnCours", 0),
        "musique": p.get("musique", ""),
        "cote": cote.get("rapport"),
        "favori": p.get("dernierRapportReference", {}).get("favoris", False),
        "statut": p.get("statut", "PARTANT"),
        "oeilleres": p.get("oeilleres", ""),
        "deferre": p.get("deferre", ""),
        "url_casaque": p.get("urlCasaque", ""),
    }


def _nom(field) -> str:
    """Extrait le nom depuis un champ qui peut être un dict {'nom':...} ou une string directe."""
    if not field:
        return ""
    if isinstance(field, dict):
        return field.get("nom", "")
    return str(field)


def _ts_to_time(ts: Optional[int]) -> Optional[str]:
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(ts / 1000).strftime("%H:%M")
    except Exception:
        return None


async def get_courses_du_jour(jour: Optional[date] = None) -> list:
    """Retourne toutes les courses du jour avec type de pari détecté."""
    jour = jour or date.today()
    prog = await get_programme(jour)
    reunions = prog.get("programme", {}).get("reunions", [])
    courses = []
    for reunion in reunions:
        r_num = reunion.get("numOfficiel") or reunion.get("numExterne")
        hippodrome = reunion.get("hippodrome", {}).get("libelleLong", "")
        for c in reunion.get("courses", []):
            parsed = parse_race(r_num, c, jour)
            if parsed:
                parsed["hippodrome"] = hippodrome
                courses.append(parsed)
    return courses
