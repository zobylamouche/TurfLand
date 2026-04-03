from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from datetime import date, datetime
import asyncio
import json

from database import create_db, cache_get, cache_set, history_get_all, history_stats, history_exists
from pmu_api import (
    get_courses_du_jour, get_participants,
    parse_participant, fmt_date
)
from scrapers import ALL_SCRAPERS
from aggregator import aggregate, merge_with_participants
from results import save_race_result


@asynccontextmanager
async def lifespan(app):
    create_db()
    yield


app = FastAPI(title="Turfland API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────
# PROGRAMME
# ─────────────────────────────────────────────

@app.get("/api/programme")
async def get_programme(jour: str = Query(default=None)):
    d = _parse_date(jour)
    courses = await get_courses_du_jour(d)
    return {"date": fmt_date(d), "courses": courses}


# ─────────────────────────────────────────────
# DÉTAIL COURSE + AUTO-SAVE RÉSULTAT
# ─────────────────────────────────────────────

@app.get("/api/course/{reunion}/{course_num}")
async def get_course_detail(reunion: int, course_num: int, jour: str = Query(default=None)):
    d = _parse_date(jour)
    date_str = fmt_date(d)

    # Cache
    cached = cache_get(date_str, reunion, course_num)
    if cached:
        # Si course terminée et pas encore dans l'historique → sauvegarde en arrière-plan
        if cached.get("race", {}).get("statut") == "ARRIVEE_DEFINITIVE_COMPLETE":
            if not history_exists(date_str, reunion, course_num):
                asyncio.create_task(_auto_save_result(d, reunion, course_num, cached))
        return cached

    # Infos course
    courses = await get_courses_du_jour(d)
    course_info = next(
        (c for c in courses if c["reunion_num"] == reunion and c["course_num"] == course_num),
        {}
    )
    if not course_info:
        raise HTTPException(404, "Course introuvable")

    # Partants
    raw_parts = await get_participants(d, reunion, course_num)
    participants = [parse_participant(p) for p in raw_parts]

    # Pronostics
    all_preds = await _run_scrapers()
    type_pari = course_info.get("type_pari")
    preds_for_type = [p for p in all_preds if p["type_pari"] == type_pari] if type_pari else []
    aggregated = aggregate(preds_for_type, nb_partants=len(participants))
    merged = merge_with_participants(aggregated, participants)

    result = {"race": course_info, "participants": merged, "predictions": aggregated}
    cache_set(date_str, reunion, course_num, result)

    # Auto-save si déjà terminée
    if course_info.get("statut") == "ARRIVEE_DEFINITIVE_COMPLETE":
        if not history_exists(date_str, reunion, course_num):
            asyncio.create_task(_auto_save_result(d, reunion, course_num, result))

    return result


async def _auto_save_result(d: date, reunion: int, course: int, data: dict):
    """Tâche background : fetch rapports PMU et sauvegarde dans race_history."""
    try:
        # Récupère l'ordre d'arrivée depuis les participants (statut arrivee)
        raw_parts = await get_participants(d, reunion, course)
        arrivee = _extract_arrivee(raw_parts)
        if not arrivee:
            return
        await save_race_result(
            d, reunion, course,
            data["race"],
            data["participants"],
            data["predictions"],
            arrivee,
        )
    except Exception as e:
        print(f"[auto-save] erreur R{reunion}C{course}: {e}")


def _extract_arrivee(raw_parts: list) -> list[int]:
    """Extrait l'ordre d'arrivée depuis les participants bruts PMU."""
    # Méthode 1 : ordreArrivee dans les données de course
    arrives = [(p.get("ordreArrivee", 99), p.get("numPmu")) for p in raw_parts
               if p.get("ordreArrivee") and p.get("statut") != "NON_PARTANT"]
    if arrives:
        arrives.sort()
        return [num for _, num in arrives if num]

    # Méthode 2 : tri par ordreArrivee dans la réponse participants
    sorted_parts = [p for p in raw_parts if p.get("ordreArrivee")]
    sorted_parts.sort(key=lambda x: x.get("ordreArrivee", 99))
    return [p["numPmu"] for p in sorted_parts if p.get("numPmu")]


# ─────────────────────────────────────────────
# HISTORIQUE & STATISTIQUES
# ─────────────────────────────────────────────

@app.get("/api/history")
async def get_history(
    limit: int = Query(default=50, le=200),
    type_pari: str = Query(default=None),
):
    """Retourne l'historique des courses enregistrées."""
    rows = history_get_all(limit=limit, type_pari=type_pari)
    # Désérialise les champs JSON
    for r in rows:
        for field in ("prediction_json", "arrivee_json", "sources_json", "positions_json"):
            if r.get(field):
                try:
                    r[field.replace("_json", "")] = json.loads(r[field])
                except Exception:
                    pass
    return {"total": len(rows), "courses": rows}


@app.get("/api/stats")
async def get_stats():
    """Retourne les statistiques globales de prédiction."""
    return history_stats()


@app.post("/api/course/{reunion}/{course_num}/save")
async def force_save_result(reunion: int, course_num: int, jour: str = Query(default=None)):
    """Force la sauvegarde du résultat d'une course (si oublié)."""
    d = _parse_date(jour)
    date_str = fmt_date(d)
    cached = cache_get(date_str, reunion, course_num)
    if not cached:
        raise HTTPException(404, "Course non trouvée dans le cache")

    raw_parts = await get_participants(d, reunion, course_num)
    arrivee = _extract_arrivee(raw_parts)
    if not arrivee:
        raise HTTPException(400, "Ordre d'arrivée non disponible (course non terminée ?)")

    record = await save_race_result(
        d, reunion, course_num,
        cached["race"], cached["participants"], cached["predictions"], arrivee
    )
    return {"status": "sauvegardé", "record": record}


# ─────────────────────────────────────────────
# UTILITAIRES
# ─────────────────────────────────────────────

@app.get("/api/scrape")
async def run_scrape():
    results = await _run_scrapers()
    return {"nb_predictions": len(results), "predictions": results}


@app.delete("/api/cache")
async def clear_cache():
    from database import get_conn
    with get_conn() as conn:
        conn.execute("DELETE FROM race_cache WHERE date=?", (fmt_date(date.today()),))
        conn.commit()
    return {"status": "cache vidé"}


def _parse_date(jour: str | None) -> date:
    if jour:
        try:
            return datetime.strptime(jour, "%d%m%Y").date()
        except ValueError:
            raise HTTPException(400, "Format date invalide, utiliser JJMMAAAA")
    return date.today()


async def _run_scrapers() -> list[dict]:
    tasks = [scraper() for scraper in ALL_SCRAPERS.values()]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    all_preds = []
    for name, result in zip(ALL_SCRAPERS.keys(), results):
        if isinstance(result, Exception):
            print(f"[scraper:{name}] erreur: {result}")
        elif result:
            all_preds.extend(result)
    return all_preds


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
