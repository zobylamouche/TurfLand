"""
Scraper pour turf-fr.com
Structure : liste <ul><li> avec numéros de chevaux
Section "Pronostic Monsieur TURF (N chevaux)"
"""
import re
from bs4 import BeautifulSoup
from .base import fetch_html, parse_numbers


async def scrape_turf_fr() -> list[dict]:
    url = "https://www.turf-fr.com/pronostics-quinte"
    html = await fetch_html(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    nums = _extract_from_list(soup)

    if len(nums) < 3:
        return []

    results = []
    for type_pari in ["QUINTE_PLUS", "QUARTE_PLUS", "TIERCE"]:
        results.append({
            "source": "turf-fr",
            "type_pari": type_pari,
            "chevaux": nums[:7],
        })
    return results


def _extract_from_list(soup) -> list[int]:
    """Extrait depuis les <ul><li> de turf-fr."""
    nums = []
    seen = set()

    # Cherche les sections pronostics
    for section in soup.find_all(["section", "div", "article"],
                                  class_=re.compile(r"prono|selec|pick|monsieur", re.I)):
        for li in section.find_all("li"):
            txt = li.get_text(strip=True)
            m = re.match(r"^(\d{1,2})$", txt)
            if m:
                v = int(m.group(1))
                if 1 <= v <= 24 and v not in seen:
                    nums.append(v)
                    seen.add(v)
        if len(nums) >= 3:
            return nums[:8]

    # Fallback : toutes les <li> avec un seul numéro
    for li in soup.find_all("li"):
        txt = li.get_text(strip=True)
        m = re.match(r"^(\d{1,2})$", txt)
        if m:
            v = int(m.group(1))
            if 1 <= v <= 24 and v not in seen:
                nums.append(v)
                seen.add(v)

    return nums[:8] if len(nums) >= 3 else []
