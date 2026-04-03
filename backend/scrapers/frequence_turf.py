"""
Scraper pour frequence-turf.fr
Page principale = liste d'articles. On suit le lien de l'article du jour.
L'article contient des patterns : "base : N", "tocard : N", "sélection : N N N..."
"""
import re
from datetime import date
from bs4 import BeautifulSoup
from .base import fetch_html, parse_numbers

INDEX_URL = "https://frequence-turf.fr/pronostics-quinte/"
PRESSE_URL = "https://frequence-turf.fr/pronostics-presse-pmu-quinte-du-jour/"


async def scrape_frequence_turf() -> list[dict]:
    results = []

    # 1. Essaie de trouver l'article du jour
    article_nums = await _scrape_article()
    if article_nums:
        for type_pari in ["QUINTE_PLUS", "QUARTE_PLUS", "TIERCE"]:
            results.append({
                "source": "frequence-turf",
                "type_pari": type_pari,
                "chevaux": article_nums[:7],
            })

    return results


async def _scrape_article() -> list[int]:
    """Suit le premier lien d'article de la page index et extrait les numéros."""
    html = await fetch_html(INDEX_URL)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")

    # Cherche le lien vers l'article le plus récent
    article_url = None
    for a in soup.find_all("a", href=re.compile(r"/pronostic-quinte-", re.I)):
        href = a.get("href", "")
        if href.startswith("http"):
            article_url = href
        else:
            article_url = "https://frequence-turf.fr" + href
        break

    if not article_url:
        return []

    article_html = await fetch_html(article_url)
    if not article_html:
        return []

    soup2 = BeautifulSoup(article_html, "lxml")
    article = soup2.find("article") or soup2.find("div", class_=re.compile(r"entry|post-content|article-content", re.I))
    if not article:
        article = soup2.find("main") or soup2.body

    text = article.get_text(" ", strip=True) if article else ""

    # Cherche les labels connus + les numéros qui suivent
    nums_ordered = []
    seen = set()

    patterns = [
        r"(?:base|cheval de base)[^\d]{0,20}(\d{1,2})",
        r"(?:tocard|outsider)[^\d]{0,20}(\d{1,2})",
        r"(?:s[eé]lection|nos? chevaux|pronostic)[^\d]{0,30}((?:\d{1,2}[\s\-,/]*){3,})",
        r"(?:couple|duo)[^\d]{0,20}((?:\d{1,2}[\s\-,/]*){2,})",
    ]

    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            for n in parse_numbers(m.group(1)):
                if n not in seen:
                    nums_ordered.append(n)
                    seen.add(n)

    # Fallback : tous les numéros dans l'article dans l'ordre
    if len(nums_ordered) < 3:
        nums_ordered = parse_numbers(text)

    return nums_ordered[:7]
