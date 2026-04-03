"""
Scraper pour coin-turf.fr
URL quinté : https://www.coin-turf.fr/pronostics-pmu/quinte/
Structure : tableau avec N° + Cheval, sections "Base" et "Outsiders"
Encodage : UTF-8
"""
import re
from bs4 import BeautifulSoup
from .base import fetch_html, parse_numbers


async def scrape_coin_turf() -> list[dict]:
    results = []
    url = "https://www.coin-turf.fr/pronostics-pmu/quinte/"

    html = await fetch_html(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    nums = _extract_from_table(soup)

    if not nums:
        # Fallback : cherche des patterns textuels
        text = soup.get_text(" ")
        m = re.search(r"(?:base|s[eé]lection|choix)[^\d]{0,30}((?:\d{1,2}[\s,]+){2,})", text, re.I)
        if m:
            nums = parse_numbers(m.group(1))

    if len(nums) < 3:
        return []

    for type_pari in ["QUINTE_PLUS", "QUARTE_PLUS", "TIERCE"]:
        results.append({
            "source": "coin-turf",
            "type_pari": type_pari,
            "chevaux": nums[:7],
        })

    return results


def _extract_from_table(soup) -> list[int]:
    """Extrait les numéros depuis le tableau de la page coin-turf."""
    nums = []
    seen = set()

    # Cherche toutes les tables
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all("td")
            if not cells:
                continue
            # Première cellule = numéro ?
            first = cells[0].get_text(strip=True)
            m = re.match(r"^(\d{1,2})$", first)
            if m:
                v = int(m.group(1))
                if 1 <= v <= 24 and v not in seen:
                    nums.append(v)
                    seen.add(v)

    if len(nums) >= 3:
        return nums[:8]

    # Cherche des spans/divs avec un seul numéro (style "pill")
    for el in soup.find_all(["span", "div", "li"], string=re.compile(r"^\s*\d{1,2}\s*$")):
        txt = el.get_text(strip=True)
        m = re.match(r"^(\d{1,2})$", txt)
        if m:
            v = int(m.group(1))
            if 1 <= v <= 24 and v not in seen:
                nums.append(v)
                seen.add(v)

    return nums[:8] if len(nums) >= 3 else []
