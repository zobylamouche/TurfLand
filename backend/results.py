"""
Fetch des résultats officiels PMU et calcul du gain basé sur notre prédiction.

Logique de gain :
  - On prend nos N premiers chevaux par confiance (3 pour Tiercé, 4 pour Quarté, 5 pour Quinté)
  - On compare avec l'arrivée officielle
  - ORDRE     : nos N chevaux dans le bon ordre = rapport ordre
  - DESORDRE  : nos N chevaux présents mais pas dans l'ordre = rapport désordre
  - BONUS4    : Quinté+ — 4 de nos 5 dans l'arrivée (dans l'ordre des 5 premiers) = rapport bonus4
  - BONUS3    : Quinté+ — 3 de nos 5 dans l'arrivée = rapport bonus3
  - RIEN      : moins de 3 chevaux communs
"""
import httpx
import json
from datetime import date
from pmu_api import fmt_date
from database import history_save, history_exists

BASE_ONLINE = "https://online.turfinfo.api.pmu.fr/rest/client/1"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

# Mise de base PMU (1.50€ pour la plupart des combinés)
MISE_BASE = 1.5

NB_CHEVAUX = {
    "TIERCE":      3,
    "QUARTE_PLUS": 4,
    "QUINTE_PLUS": 5,
}


async def fetch_rapports(jour: date, reunion: int, course: int) -> dict:
    """Récupère les rapports définitifs depuis l'API PMU."""
    url = f"{BASE_ONLINE}/programme/{fmt_date(jour)}/R{reunion}/C{course}/rapports-definitifs"
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            return r.json()
    except Exception as e:
        print(f"[results] rapports error R{reunion}C{course}: {e}")
        return {}


def parse_rapports(raw: dict) -> dict:
    """
    Extrait les rapports utiles depuis la réponse API.
    Retourne un dict plat : {tierce_ordre, tierce_desordre, quarte_ordre, ...}
    """
    result = {}
    rapports = raw.get("rapportsDefinitifs") or raw.get("rapports") or []

    for r in rapports:
        code = r.get("codePari", "").upper()
        # Rapport simple (liste de combinaisons gagnantes)
        combinaisons = r.get("combinaisonRapports") or r.get("rapportBase") or []
        if isinstance(combinaisons, dict):
            combinaisons = [combinaisons]

        for combo in combinaisons:
            rapport = combo.get("rapport") or combo.get("dividende") or 0
            type_rapport = combo.get("typeRapport", "").upper()

            if code == "TIERCE":
                if "DESORDRE" in type_rapport or "DESORDRE" in code:
                    result["tierce_desordre"] = rapport
                else:
                    result["tierce_ordre"] = rapport

            elif code in ("QUARTE_PLUS", "QUARTE"):
                if "DESORDRE" in type_rapport:
                    result["quarte_desordre"] = rapport
                else:
                    result["quarte_ordre"] = rapport

            elif code in ("QUINTE_PLUS", "QUINTE"):
                if "BONUS_4" in type_rapport or "BONUS4" in type_rapport:
                    result["bonus4"] = rapport
                elif "BONUS_3" in type_rapport or "BONUS3" in type_rapport:
                    result["bonus3"] = rapport
                elif "DESORDRE" in type_rapport:
                    result["quinte_desordre"] = rapport
                else:
                    result["quinte_ordre"] = rapport

    return result


def compute_gain(prediction: list[int], arrivee: list[int], type_pari: str, rapports: dict) -> tuple[str, float, int, list]:
    """
    Compare la prédiction avec l'arrivée officielle.
    prediction : nos chevaux ordonnés par confiance
    arrivee    : liste officielle (ex: [9, 5, 3, 11, 13])
    Retourne : (type_gain, gain_realise, chevaux_communs, positions)
    """
    n = NB_CHEVAUX.get(type_pari, 3)
    nos_chevaux = prediction[:n]
    arrivee_top = arrivee[:n]

    # Positions réelles de nos pronostics dans l'arrivée complète
    positions = []
    for cheval in nos_chevaux:
        try:
            pos = arrivee.index(cheval) + 1
        except ValueError:
            pos = None
        positions.append({"num": cheval, "position_reelle": pos})

    chevaux_communs = sum(1 for c in nos_chevaux if c in arrivee_top)

    # ── Tiercé ──
    if type_pari == "TIERCE":
        if nos_chevaux == arrivee_top:
            gain = (rapports.get("tierce_ordre", 0) or 0) * MISE_BASE
            return "ORDRE", round(gain, 2), chevaux_communs, positions
        elif chevaux_communs == 3:
            gain = (rapports.get("tierce_desordre", 0) or 0) * MISE_BASE
            return "DESORDRE", round(gain, 2), chevaux_communs, positions
        return "RIEN", 0.0, chevaux_communs, positions

    # ── Quarté+ ──
    elif type_pari == "QUARTE_PLUS":
        if nos_chevaux == arrivee_top:
            gain = (rapports.get("quarte_ordre", 0) or 0) * MISE_BASE
            return "ORDRE", round(gain, 2), chevaux_communs, positions
        elif chevaux_communs == 4:
            gain = (rapports.get("quarte_desordre", 0) or 0) * MISE_BASE
            return "DESORDRE", round(gain, 2), chevaux_communs, positions
        return "RIEN", 0.0, chevaux_communs, positions

    # ── Quinté+ ──
    elif type_pari == "QUINTE_PLUS":
        if nos_chevaux == arrivee_top:
            gain = (rapports.get("quinte_ordre", 0) or 0) * MISE_BASE
            return "ORDRE", round(gain, 2), chevaux_communs, positions
        elif chevaux_communs == 5:
            gain = (rapports.get("quinte_desordre", 0) or 0) * MISE_BASE
            return "DESORDRE", round(gain, 2), chevaux_communs, positions
        elif chevaux_communs >= 4:
            gain = (rapports.get("bonus4", 0) or 0) * MISE_BASE
            return "BONUS4", round(gain, 2), chevaux_communs, positions
        elif chevaux_communs >= 3:
            gain = (rapports.get("bonus3", 0) or 0) * MISE_BASE
            return "BONUS3", round(gain, 2), chevaux_communs, positions
        return "RIEN", 0.0, chevaux_communs, positions

    return "RIEN", 0.0, chevaux_communs, positions


async def save_race_result(
    jour: date,
    reunion: int,
    course: int,
    race_info: dict,
    participants: list[dict],
    predictions: dict,
    arrivee: list[int],
):
    """
    Sauvegarde le résultat d'une course terminée dans race_history.
    Appelé automatiquement depuis main.py quand statut = ARRIVEE_DEFINITIVE_COMPLETE.
    """
    type_pari = race_info.get("type_pari")
    if not type_pari or not arrivee:
        return

    # Notre prédiction = chevaux triés par confiance décroissante
    prediction = [
        p["num_pmu"] for p in sorted(participants, key=lambda x: -x.get("confidence", 0))
        if p.get("statut") != "NON_PARTANT"
    ]

    # Rapports PMU
    raw_rapports = await fetch_rapports(jour, reunion, course)
    rapports = parse_rapports(raw_rapports)

    # Calcul du gain
    type_gain, gain, communs, positions = compute_gain(prediction, arrivee, type_pari, rapports)

    record = {
        "date": fmt_date(jour),
        "reunion_num": reunion,
        "course_num": course,
        "libelle": race_info.get("libelle", ""),
        "hippodrome": race_info.get("hippodrome", ""),
        "type_pari": type_pari,
        "heure_depart": race_info.get("heure_depart"),
        "distance": race_info.get("distance"),
        "discipline": race_info.get("discipline"),

        "prediction_json": json.dumps(prediction),
        "nb_sources": predictions.get("nb_sources", 0),
        "sources_json": json.dumps(predictions.get("sources", [])),

        "arrivee_json": json.dumps(arrivee),

        "rapport_tierce_ordre":    rapports.get("tierce_ordre"),
        "rapport_tierce_desordre": rapports.get("tierce_desordre"),
        "rapport_quarte_ordre":    rapports.get("quarte_ordre"),
        "rapport_quarte_desordre": rapports.get("quarte_desordre"),
        "rapport_quinte_ordre":    rapports.get("quinte_ordre"),
        "rapport_quinte_desordre": rapports.get("quinte_desordre"),
        "rapport_bonus4":          rapports.get("bonus4"),
        "rapport_bonus3":          rapports.get("bonus3"),
        "mise_base": MISE_BASE,

        "type_gain": type_gain,
        "gain_realise": gain,
        "chevaux_communs": communs,
        "positions_json": json.dumps(positions),
    }

    history_save(record)
    print(f"[results] R{reunion}C{course} {race_info.get('libelle')} → {type_gain} gain={gain}€ ({communs}/{NB_CHEVAUX.get(type_pari,3)} chevaux)")
    return record
