# Modèles simples (dataclasses) — pas d'ORM, sqlite3 natif utilisé dans database.py
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Participant:
    num_pmu: int
    nom: str
    age: Optional[int] = None
    sexe: Optional[str] = None
    driver: Optional[str] = None
    entraineur: Optional[str] = None
    proprietaire: Optional[str] = None
    nb_courses: int = 0
    nb_victoires: int = 0
    nb_places: int = 0
    gains_carriere: int = 0
    gains_annee: int = 0
    musique: Optional[str] = None
    cote: Optional[float] = None
    favori: bool = False
    statut: str = "PARTANT"
    oeilleres: Optional[str] = None
    deferre: Optional[str] = None
    url_casaque: Optional[str] = None
    # Champs agrégés (remplis après agrégation)
    confidence: float = 0
    nb_sources: int = 0
    rang_moyen: float = 99
    score_brut: float = 0
    dans_pronostics: bool = False
