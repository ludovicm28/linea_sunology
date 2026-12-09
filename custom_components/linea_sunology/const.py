"""Constantes de l'intégration LINEA Sunology.

Mode simulation par défaut. Le mode « lecture seule » lit uniquement les états
d'entités Sunology déjà présentes dans Home Assistant : aucun appel réseau,
aucune écriture et aucune commande constructeur.
"""

DOMAIN = "linea_sunology"
NAME = "LINEA Sunology"
VERSION = "0.2.0"

CONF_SIMULATION = "simulation"
CONF_MODE = "mode"
CONF_SOURCES = "sources"
CONF_SCAN_INTERVAL = "scan_interval"

MODE_SIMULATION = "simulation"
MODE_READ_ONLY = "read_only"
MODES = (MODE_SIMULATION, MODE_READ_ONLY)
DEFAULT_MODE = MODE_SIMULATION

DEFAULT_SIMULATION = True
DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 300

PLATFORMS = ("sensor", "number", "select", "button")

# Sources Sunology lues en mode « lecture seule ». Les clés sont stables et
# servent aussi de clés de formulaire dans le config flow.
SOURCE_BATTERY_SOC = "battery_soc"
SOURCE_BATTERY_STATUS = "battery_status"
SOURCE_MIN_SOC = "min_soc"
SOURCE_WORKING_MODE = "working_mode"
SOURCE_PV_POWER = "pv_power"
SOURCE_GRID_POWER = "grid_power"
SOURCE_IMPORT_ENERGY = "import_energy"
SOURCE_EXPORT_ENERGY = "export_energy"

SOURCE_KEYS = (
    SOURCE_BATTERY_SOC,
    SOURCE_BATTERY_STATUS,
    SOURCE_MIN_SOC,
    SOURCE_WORKING_MODE,
    SOURCE_PV_POWER,
    SOURCE_GRID_POWER,
    SOURCE_IMPORT_ENERGY,
    SOURCE_EXPORT_ENERGY,
)

SOURCE_DOMAINS = {
    SOURCE_BATTERY_SOC: "sensor",
    SOURCE_BATTERY_STATUS: "sensor",
    SOURCE_MIN_SOC: "number",
    SOURCE_WORKING_MODE: "select",
    SOURCE_PV_POWER: "sensor",
    SOURCE_GRID_POWER: "sensor",
    SOURCE_IMPORT_ENERGY: "sensor",
    SOURCE_EXPORT_ENERGY: "sensor",
}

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

# Message commun aux entités non modifiables en lecture seule.
READ_ONLY_ERROR = (
    "Lecture seule : aucune commande réelle n'est autorisée. "
    "Modifiez la source Sunology directement si nécessaire."
)
