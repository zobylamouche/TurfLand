"""
Scraper pour pronostics-turf.info/presse.php
Agrège les pronostics de la PRESSE HIPPIQUE : AIP, Canal+, Europe 1,
Equidia, Geny, Bilto, Beur FM, Cocktail FM, Courrier de l'Ouest, etc.
Encodage : iso-8859-1

Structure de la page :
  Source NomSource N1 N2 N3 N4 N5 N6 N7 N8
ex: "AIP 4 9 6 5 11 13 10 12"
    "Canal + 9 5 3 11 7 4 13 10"

On extrait TOUTES les sources disponibles et on les retourne individuellement.
"""
import re
from bs4 import BeautifulSoup
from .base import fetch_html, parse_numbers


URL = "https://pronostics-turf.info/presse.php"

# Sources connues à exclure (pas des pronostics)
EXCLUDE_KEYWORDS = {"javascript", "cliquez", "voir", "suite", "musique", "partants", "archives"}


async def scrape_presse_turf() -> list[dict]:
    html = await fetch_html(URL, encoding="iso-8859-1")
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []

    # Normalise les espaces insécables (\xa0) en espaces normaux
    full_text = soup.get_text(" ").replace("\xa0", " ")
    type_pari = _detect_type_pari(full_text)

    # Structure : "NomSource   N1   N2   N3   N4   N5   N6   N7   N8"
    # Les nombres sont séparés par des espaces multiples (après nettoyage \xa0)
    # Pattern : nom de source (lettres/espaces/points/+) suivi de 4+ numéros
    pattern = re.compile(
        r"([A-ZÉÈÊÀÂÙÛa-zéèêàâùû][A-ZÉÈÊÀÂÙÛa-zéèêàâùû\d\s\.\+\-\[\]]{1,45}?)"
        r"\s{2,}"  # au moins 2 espaces séparent le nom des numéros
        r"((?:\d{1,2}\s+){3,}\d{1,2})",
        re.UNICODE
    )

    seen_sources = set()
    for m in pattern.finditer(full_text):
        source_name = m.group(1).strip()
        nums_text = m.group(2)
        if any(kw in source_name.lower() for kw in EXCLUDE_KEYWORDS):
            continue
        if source_name in seen_sources:
            continue
        nums = parse_numbers(nums_text, min_count=4)
        if nums:
            seen_sources.add(source_name)
            results.append({
                "source": f"presse:{source_name}",
                "type_pari": type_pari,
                "chevaux": nums[:8],
                "label": source_name,
            })

    print(f"[presse-turf] {len(results)} sources trouvées")
    return results


def _detect_type_pari(text: str) -> str:
    """Détecte le type de pari principal de la page."""
    text_lower = text.lower()
    if "quinté" in text_lower or "quinte" in text_lower:
        return "QUINTE_PLUS"
    if "quarté" in text_lower or "quarte" in text_lower:
        return "QUARTE_PLUS"
    return "QUINTE_PLUS"
