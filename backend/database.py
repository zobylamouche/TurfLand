import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).parent / "turfland.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS race_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                reunion_num INTEGER NOT NULL,
                course_num INTEGER NOT NULL,
                data_json TEXT NOT NULL,
                fetched_at TEXT DEFAULT (datetime('now')),
                UNIQUE(date, reunion_num, course_num)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scraper_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                date TEXT,
                status TEXT,
                message TEXT,
                scraped_at TEXT DEFAULT (datetime('now'))
            )
        """)
        # ─── Historique des résultats ───────────────────────────────────────
        conn.execute("""
            CREATE TABLE IF NOT EXISTS race_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                -- Identité de la course
                date TEXT NOT NULL,
                reunion_num INTEGER NOT NULL,
                course_num INTEGER NOT NULL,
                libelle TEXT,
                hippodrome TEXT,
                type_pari TEXT,          -- QUINTE_PLUS, QUARTE_PLUS, TIERCE
                heure_depart TEXT,
                distance INTEGER,
                discipline TEXT,

                -- Notre prédiction (N premiers chevaux par confiance)
                prediction_json TEXT,    -- [5, 9, 11, 3, 13, ...]
                nb_sources INTEGER DEFAULT 0,
                sources_json TEXT,       -- liste des sources utilisées

                -- Résultat réel PMU
                arrivee_json TEXT,       -- [9, 5, 3, 11, 13] (ordre officiel)

                -- Rapports PMU (mise minimale)
                rapport_tierce_ordre REAL,
                rapport_tierce_desordre REAL,
                rapport_quarte_ordre REAL,
                rapport_quarte_desordre REAL,
                rapport_quinte_ordre REAL,
                rapport_quinte_desordre REAL,
                rapport_bonus4 REAL,     -- Quinté+ bonus 4 chevaux
                rapport_bonus3 REAL,     -- Quinté+ bonus 3 chevaux
                mise_base REAL DEFAULT 1.5,

                -- Analyse de notre prédiction
                type_gain TEXT,          -- ORDRE, DESORDRE, BONUS4, BONUS3, RIEN
                gain_realise REAL DEFAULT 0,   -- rapport * mise_base
                chevaux_communs INTEGER DEFAULT 0, -- combien de nos chevaux sont dans l'arrivée
                positions_json TEXT,     -- position réelle de chacun de nos pronostics

                saved_at TEXT DEFAULT (datetime('now')),

                UNIQUE(date, reunion_num, course_num)
            )
        """)
        conn.commit()


# ─── Cache ──────────────────────────────────────────────────────────────────

def cache_get(date: str, reunion: int, course: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT data_json FROM race_cache WHERE date=? AND reunion_num=? AND course_num=?",
            (date, reunion, course)
        ).fetchone()
    return json.loads(row["data_json"]) if row else None


def cache_set(date: str, reunion: int, course: int, data: dict):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO race_cache (date, reunion_num, course_num, data_json)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(date, reunion_num, course_num)
               DO UPDATE SET data_json=excluded.data_json, fetched_at=datetime('now')""",
            (date, reunion, course, json.dumps(data, ensure_ascii=False))
        )
        conn.commit()


# ─── Historique ─────────────────────────────────────────────────────────────

def history_exists(date: str, reunion: int, course: int) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM race_history WHERE date=? AND reunion_num=? AND course_num=?",
            (date, reunion, course)
        ).fetchone()
    return row is not None


def history_save(record: dict):
    """Insère ou met à jour un enregistrement dans race_history."""
    cols = [
        "date", "reunion_num", "course_num", "libelle", "hippodrome",
        "type_pari", "heure_depart", "distance", "discipline",
        "prediction_json", "nb_sources", "sources_json",
        "arrivee_json",
        "rapport_tierce_ordre", "rapport_tierce_desordre",
        "rapport_quarte_ordre", "rapport_quarte_desordre",
        "rapport_quinte_ordre", "rapport_quinte_desordre",
        "rapport_bonus4", "rapport_bonus3", "mise_base",
        "type_gain", "gain_realise", "chevaux_communs", "positions_json",
    ]
    placeholders = ", ".join("?" for _ in cols)
    updates = ", ".join(f"{c}=excluded.{c}" for c in cols if c not in ("date", "reunion_num", "course_num"))
    values = [record.get(c) for c in cols]

    with get_conn() as conn:
        conn.execute(
            f"""INSERT INTO race_history ({', '.join(cols)})
                VALUES ({placeholders})
                ON CONFLICT(date, reunion_num, course_num)
                DO UPDATE SET {updates}""",
            values
        )
        conn.commit()


def history_get_all(limit: int = 100, type_pari: str = None) -> list[dict]:
    with get_conn() as conn:
        if type_pari:
            rows = conn.execute(
                "SELECT * FROM race_history WHERE type_pari=? ORDER BY date DESC, heure_depart DESC LIMIT ?",
                (type_pari, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM race_history ORDER BY date DESC, heure_depart DESC LIMIT ?",
                (limit,)
            ).fetchall()
    return [dict(r) for r in rows]


def history_stats() -> dict:
    """Calcule les statistiques globales."""
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM race_history").fetchone()[0]
        if total == 0:
            return {"total": 0}

        gains = conn.execute("""
            SELECT
                type_pari,
                COUNT(*) as nb,
                SUM(gain_realise) as gain_total,
                AVG(gain_realise) as gain_moyen,
                SUM(mise_base) as mise_totale,
                SUM(CASE WHEN type_gain != 'RIEN' THEN 1 ELSE 0 END) as nb_gagnant,
                SUM(CASE WHEN type_gain = 'ORDRE' THEN 1 ELSE 0 END) as nb_ordre,
                SUM(CASE WHEN type_gain = 'DESORDRE' THEN 1 ELSE 0 END) as nb_desordre,
                SUM(CASE WHEN type_gain IN ('BONUS4','BONUS3') THEN 1 ELSE 0 END) as nb_bonus,
                AVG(chevaux_communs) as moy_chevaux_communs
            FROM race_history
            GROUP BY type_pari
        """).fetchall()

        par_type = {r["type_pari"]: dict(r) for r in gains}

        global_row = conn.execute("""
            SELECT
                COUNT(*) as nb,
                SUM(gain_realise) as gain_total,
                SUM(mise_base) as mise_totale,
                SUM(CASE WHEN type_gain != 'RIEN' THEN 1 ELSE 0 END) as nb_gagnant
            FROM race_history
        """).fetchone()

        # Dernières 7 courses
        recent = conn.execute("""
            SELECT date, libelle, type_pari, type_gain, gain_realise, mise_base, chevaux_communs
            FROM race_history
            ORDER BY date DESC, heure_depart DESC
            LIMIT 10
        """).fetchall()

        # Meilleur gain
        best = conn.execute(
            "SELECT libelle, date, type_gain, gain_realise FROM race_history ORDER BY gain_realise DESC LIMIT 1"
        ).fetchone()

    return {
        "total": total,
        "global": dict(global_row),
        "par_type": par_type,
        "recent": [dict(r) for r in recent],
        "meilleur_gain": dict(best) if best else None,
    }
