from .zone_turf import scrape_zone_turf
from .frequence_turf import scrape_frequence_turf
from .coin_turf import scrape_coin_turf
from .turf_fr import scrape_turf_fr
from .presse_turf import scrape_presse_turf

ALL_SCRAPERS = {
    "presse-turf": scrape_presse_turf,   # agrège : Canal+, Europe 1, Equidia, Geny, Bilto...
    "zone-turf": scrape_zone_turf,
    "frequence-turf": scrape_frequence_turf,
    "coin-turf": scrape_coin_turf,
    "turf-fr": scrape_turf_fr,
}
