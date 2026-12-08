"""Constantes de l'intégration LINEA Sunology.

Phase 1 : simulation uniquement. Aucune constante de cette version ne déclenche
de commande réelle vers une batterie ou un STREAM.
"""

DOMAIN = "linea_sunology"
NAME = "LINEA Sunology"
VERSION = "0.1.0"

CONF_SIMULATION = "simulation"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SIMULATION = True
DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 300

PLATFORMS = ("sensor", "number", "select", "button")

# Modes officiels Storey de la référence 1.5.0. Ils sont conservés tels quels
# pour éviter toute traduction approximative. CUSTOM_REMOTE est le seul mode
# dans lequel l'intégration officielle applique setPower.
STOREY_WORKING_MODES = (
    "UNDEFINED",
    "CLOUD_SCHEDULE",
    "HUB_REMOTE",
    "CUSTOM_REMOTE",
)

# Bornes officielles du SoC minimum Storey.
STOREY_MIN_SOC_MIN = 5
STOREY_MIN_SOC_MAX = 100

# Valeur de repli officielle avant que la batterie ne publie maxCons/maxProd.
STOREY_SET_POWER_DEFAULT = 500
