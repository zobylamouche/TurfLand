"""
Scraper pour zone-turf.fr/quinte/
La même liste de chevaux sert pour Tiercé/Quarté+/Quinté+
Structure : une table principale avec les partants + pronostic zone-turf mis en avant.
"""
import re
from bs4 import BeautifulSoup
from .base import fetch_html, parse_numbers


URL = "https://www.zone-turf.fr/quinte/"


async def scrape_zone_turf() -> list[dict]:
    html = await fetch_html(URL)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []

    # Zone-turf affiche le pronostic principal avec une img picto-zt.png
    # puis les numéros en ordre de sélection
    nums = _extract_main_selection(soup)

    if not nums:
        # Fallback : cherche dans tout le texte de la page
        full = soup.get_text(" ")
        # Cherche "Zone-Turf" puis des numéros
        m = re.search(r"Zone.Turf[^0-9]{0,50}(\d[\d\s,]+)", full, re.I)
        if m:
            nums = parse_numbers(m.group(1))

    if not nums:
        # Dernier fallback : recherche générique des numéros dans la zone principale
        main = soup.find("main") or soup.find("div", id="contenu") or soup.find("div", class_=re.compile("content|main", re.I))
        if main:
            nums = parse_numbers(main.get_text(" "))

    if len(nums) < 3:
        return []

    # La même sélection vaut pour T/Q/Q
    for type_pari in ["QUINTE_PLUS", "QUARTE_PLUS", "TIERCE"]:
        results.append({
            "source": "zone-turf",
            "type_pari": type_pari,
            "chevaux": nums[:7],
        })

    return results


def _extract_main_selection(soup) -> list[int]:
    """Cherche le pronostic principal de zone-turf."""
    # Méthode 1 : img picto-zt
    img = soup.find("img", src=re.compile(r"picto.zt|logo.zt", re.I))
    if img:
        parent = img.find_parent(["tr", "div", "td"])
        if parent:
            nums = parse_numbers(parent.get_text(" "))
            if nums:
                return nums

    # Méthode 2 : premier td/div contenant les icônes tiercé/quarté/quinté
    for img in soup.find_all("img", src=re.compile(r"small-quinte|quinte\.svg", re.I)):
        row = img.find_parent("tr") or img.find_parent("div")
        if row:
            nums = parse_numbers(row.get_text(" "))
            if len(nums) >= 3:
                return nums

    # Méthode 3 : cherche toutes les cellules de la table #engages
    table = soup.find("table", id="engages") or soup.find("table", id=re.compile("engag|partant", re.I))
    if table:
        # Les numéros PMU sont dans la première colonne
        nums = []
        seen = set()
        for row in table.find_all("tr")[1:]:  # skip header
            cells = row.find_all("td")
            if cells:
                txt = cells[0].get_text(strip=True)
                m = re.match(r"^(\d{1,2})$", txt)
                if m:
                    v = int(m.group(1))
                    if v not in seen:
                        nums.append(v)
                        seen.add(v)
        return nums[:7] if len(nums) >= 3 else []

    return []
