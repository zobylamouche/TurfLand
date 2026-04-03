"""
Agrégateur de pronostics.
Algorithme : score de consensus pondéré par position.
  - 1er cité = 7 pts, 2e = 6 pts ... 7e = 1 pt
  - Chaque source a le même poids (évolutif plus tard)
Retourne un classement agrégé avec score de confiance.
"""
from typing import Optional


SOURCE_WEIGHTS = {
    "zone-turf": 1.0,
    "frequence-turf": 1.0,
    "coin-turf": 1.0,
    "turf-fr": 1.0,
}
# Les sources presse (presse:Canal+, presse:Europe 1...) ont un poids réduit
# car il y en a beaucoup — évite qu'elles écrasent les autres sources
PRESSE_WEIGHT = 0.5

MAX_RANK_POINTS = 7  # points pour la 1ère position


def aggregate(predictions: list[dict], nb_partants: int = 20) -> dict:
    """
    predictions : liste de dicts {source, type_pari, chevaux: [num...]}
    Retourne :
    {
      "type_pari": str,
      "classement": [{"num": int, "score": float, "nb_sources": int, "rang_moyen": float}],
      "nb_sources": int,
      "sources": [str],
      "raw": {source: [nums]}
    }
    """
    if not predictions:
        return {}

    type_pari = predictions[0]["type_pari"]
    scores: dict[int, float] = {}
    appearances: dict[int, int] = {}
    rang_sum: dict[int, float] = {}

    sources_used = []
    raw = {}

    for pred in predictions:
        source = pred["source"]
        label = pred.get("label", source)
        is_presse = source.startswith("presse:")
        weight = PRESSE_WEIGHT if is_presse else SOURCE_WEIGHTS.get(source, 1.0)
        chevaux = pred.get("chevaux", [])
        if not chevaux:
            continue
        display_key = label if is_presse else source
        sources_used.append(display_key)
        raw[display_key] = chevaux

        for i, num in enumerate(chevaux):
            pts = max(MAX_RANK_POINTS - i, 1) * weight
            scores[num] = scores.get(num, 0) + pts
            appearances[num] = appearances.get(num, 0) + 1
            rang_sum[num] = rang_sum.get(num, 0) + (i + 1)

    if not scores:
        return {}

    # Normalise le score sur 100
    max_possible = MAX_RANK_POINTS * len(sources_used)
    classement = []
    for num, score in scores.items():
        nb_s = appearances[num]
        rang_moyen = rang_sum[num] / nb_s
        confidence = round((score / max_possible) * 100, 1) if max_possible > 0 else 0
        classement.append({
            "num": num,
            "score_brut": round(score, 2),
            "confidence": confidence,
            "nb_sources": nb_s,
            "rang_moyen": round(rang_moyen, 1),
        })

    classement.sort(key=lambda x: (-x["confidence"], x["rang_moyen"]))

    return {
        "type_pari": type_pari,
        "classement": classement,
        "nb_sources": len(sources_used),
        "sources": sources_used,
        "raw": raw,
    }


def merge_with_participants(aggregated: dict, participants: list[dict]) -> list[dict]:
    """
    Enrichit le classement agrégé avec les données PMU (nom, cote, musique...).
    Les partants non cités dans les pronostics sont ajoutés en fin de liste.
    """
    if not aggregated or not participants:
        return []

    classement = {item["num"]: item for item in aggregated.get("classement", [])}
    result = []

    for p in participants:
        num = p.get("num_pmu")
        if p.get("statut") == "NON_PARTANT":
            continue
        agg = classement.pop(num, None)
        entry = {**p}
        if agg:
            entry["confidence"] = agg["confidence"]
            entry["nb_sources"] = agg["nb_sources"]
            entry["rang_moyen"] = agg["rang_moyen"]
            entry["score_brut"] = agg["score_brut"]
            entry["dans_pronostics"] = True
        else:
            entry["confidence"] = 0
            entry["nb_sources"] = 0
            entry["rang_moyen"] = 99
            entry["score_brut"] = 0
            entry["dans_pronostics"] = False
        result.append(entry)

    result.sort(key=lambda x: (-x["confidence"], x.get("cote") or 99))
    return result
