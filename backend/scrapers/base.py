"""
Classes et utilitaires de base pour les scrapers.
Chaque scraper retourne une liste de dicts :
  {
    "source": str,
    "type_pari": "TIERCE"|"QUARTE_PLUS"|"QUINTE_PLUS",
    "chevaux": [1, 5, 3, 8, 2],   # numéros PMU dans l'ordre de confiance
    "label": str,                   # nom de la source/rubrique (optionnel)
  }
"""
import httpx
from bs4 import BeautifulSoup
from typing import Optional
import re

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


async def fetch_html(url: str, timeout: int = 15, encoding: Optional[str] = None) -> Optional[str]:
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=timeout, follow_redirects=True) as client:
            r = await client.get(url)
            r.raise_for_status()
            # Forcer l'encodage si spécifié (sites en iso-8859-1)
            if encoding:
                r.encoding = encoding
            elif r.encoding and r.encoding.lower() in ("iso-8859-1", "latin-1", "windows-1252"):
                r.encoding = r.encoding
            return r.text
    except Exception as e:
        print(f"[scraper] fetch error {url}: {e}")
        return None


def parse_numbers(text: str, min_count: int = 2) -> list[int]:
    """Extrait les numéros de chevaux (1-24) d'une chaîne, dédupliqués, ordonnés d'apparition."""
    nums = re.findall(r"\b(\d{1,2})\b", text)
    result = []
    seen = set()
    for n in nums:
        v = int(n)
        if 1 <= v <= 24 and v not in seen:
            result.append(v)
            seen.add(v)
    return result if len(result) >= min_count else []
