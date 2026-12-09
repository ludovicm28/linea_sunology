# LINEA Sunology

Intégration Home Assistant personnalisée pour orchestrer les batteries
**Sunology STOREY** et les **STREAM Connect/Meter**, sans remplacer ni copier
l'intégration officielle Sunology.

> **Statut : version 0.2.0 publiée, simulation et lecture seule.**
> Le mode lecture seule lit uniquement les entités déjà publiées par
> l'intégration officielle Sunology dans Home Assistant. Il n'ouvre aucune
> connexion réseau, n'écrit aucune valeur et n'envoie aucune commande.
> Le pilotage réel reste refusé par construction.
>
> Le dépôt public est
> [ludovicm28/linea_sunology](https://github.com/ludovicm28/linea_sunology).
> La release **0.2.0** est disponible dans les
> [releases GitHub](https://github.com/ludovicm28/linea_sunology/releases).
> La validation HACS passe **10 contrôles sur 10**. L'installation via le
> Marketplace a été testée en VM isolée ; la mise à jour vers 0.2.0 reste à
> vérifier.

## Objectif

LINEA Sunology est une couche d'orchestration au-dessus de l'intégration
officielle Sunology :

- lire les batteries STOREY et les STREAM Connect/Meter via les entités de
  l'intégration officielle, sans dupliquer son protocole ;
- exposer des entités LINEA cohérentes ;
- fonctionner d'abord en simulation, puis en lecture seule, puis en local avec
  commandes lorsque celles-ci seront explicitement autorisées ;
- préserver le ballon, les BYD, la Marstek, le circuit secouru et les
  automatismes Tempo.

## Modes de fonctionnement

| Mode | Source des valeurs | Écritures | Usage |
|---|---|---|---|
| **Simulation** | Backend local déterministe | Locales uniquement | Développement, tests, démonstration |
| **Lecture seule** | États des entités Sunology dans Home Assistant | **Refusées** | Observer la batterie et le STREAM réels sans risque |
| Pilotage réel | — | — | **Non autorisé dans cette version** |

La lecture seule ne contacte ni la batterie, ni le STREAM, ni le cloud : elle
lit la machine d'état de Home Assistant. Si une source est absente ou
indisponible, le capteur correspondant devient indisponible ; aucune valeur
n'est inventée.

## État actuel

- 10 entités : 7 capteurs, 1 nombre, 1 sélecteur, 1 bouton.
- Mode simulation par défaut, mode lecture seule disponible.
- En lecture seule : bouton indisponible, nombre et sélecteur non modifiables.
- Aucun appel réseau, aucun secret, aucune dépendance Python externe.
- 36 tests locaux : 22 tests unitaires et 14 tests d'intégration Home Assistant.
- Testé avec le harnais Home Assistant **2026.10.4** ; le harnais **2026.12**
  n'était pas encore publié le 9 décembre 2026.

## Prérequis

- Home Assistant **2026.12.0** ou plus récent (minimum déclaré dans
  `hacs.json`).
- HACS ou le Marketplace Home Assistant pour l'installation automatique.
- Pour la lecture seule : l'intégration officielle **Sunology** installée et
  ses entités disponibles.
- Aucune intégration Sunology n'est nécessaire pour le mode simulation.

## Installation

### Via HACS / Marketplace

1. Ajouter ce dépôt comme **dépôt personnalisé**, catégorie **Intégration** :
   `https://github.com/ludovicm28/linea_sunology`.
2. Installer **LINEA Sunology**.
3. Redémarrer Home Assistant.
4. Aller dans **Paramètres → Appareils et services → Ajouter une intégration**,
   puis choisir **LINEA Sunology**.

### Installation manuelle

Copier le dossier `custom_components/linea_sunology` dans le dossier
`custom_components` de la configuration Home Assistant, puis redémarrer.

Le dossier `custom_components/linea_sunology` est le seul dossier déployé par
HACS. Les tests, la documentation et les outils de développement restent à la
racine du dépôt.

## Configuration

Le formulaire demande :

- **Mode** : **Simulation** ou **Lecture seule**. La simulation est le mode par
  défaut.
- **Intervalle de rafraîchissement** : 10 à 300 secondes, 30 secondes par
  défaut.

En lecture seule, un second écran demande les **huit sources Sunology**. Elles
sont préremplies automatiquement à partir des `unique_id` de l'intégration
officielle 1.5.0. Le formulaire vérifie que chaque entité existe et que son
domaine correspond.

Une seule entrée de configuration est autorisée. Le bouton **Configurer** de
l'entrée permet de changer de mode ou d'intervalle sans la supprimer.

### Sources attendues sur LINEA

| Clé | Entité observée | Domaine | Unité |
|---|---|---|---|
| `battery_soc` | `sensor.batpct_10_00_3b_3c_f6_00` | `sensor` | % |
| `battery_status` | `sensor.status_10_00_3b_3c_f6_00` | `sensor` | — |
| `min_soc` | `number.storeyminsoc_10_00_3b_3c_f6_00` | `number` | % |
| `working_mode` | `select.storeyworkingmode_10_00_3b_3c_f6_00` | `select` | — |
| `pv_power` | `sensor.edpower_p2_reversed_6ce4a4fffe5cb745` | `sensor` | W |
| `grid_power` | `sensor.edpower_p3_reversed_6ce4a4fffe5cb745` | `sensor` | W |
| `import_energy` | `sensor.total_import_all_6ce4a4fffe5cb745` | `sensor` | Wh |
| `export_energy` | `sensor.total_export_all_6ce4a4fffe5cb745` | `sensor` | Wh |

Les puissances P2/P3 et les énergies totales sont exclues du Recorder sur
LINEA ; elles restent néanmoins vivantes dans la machine d'état Home Assistant.
Les énergies sont converties en kWh, les puissances en W. Le mode Storey réel
`hub_remote` est normalisé en `HUB_REMOTE`.

## Entités créées

| Type | Nom | Unité / valeurs |
|---|---|---|
| Capteur | SoC batterie | % |
| Capteur | Statut batterie | texte |
| Capteur | Puissance PV STREAM | W |
| Capteur | Puissance réseau STREAM | W |
| Capteur | Énergie importée STREAM | kWh |
| Capteur | Énergie exportée STREAM | kWh |
| Capteur | Mode de fonctionnement | `simulation` / `lecture seule`, diagnostic |
| Nombre | SoC minimum | 5 à 100 %, non modifiable en lecture seule |
| Sélecteur | Mode de travail | `UNDEFINED`, `CLOUD_SCHEDULE`, `HUB_REMOTE`, `CUSTOM_REMOTE`, non modifiable en lecture seule |
| Bouton | Redémarrer STOREY | simulation uniquement, indisponible en lecture seule |

En simulation, le nom des entités et le modèle de l'appareil portent la mention
« simulation ». Aucun service personnalisé n'est enregistré. Les entités
utilisent uniquement les services standards Home Assistant.

## Sécurité

- Aucun secret, mot de passe, jeton ou identifiant de connexion dans le dépôt.
- Aucune commande réelle : ni le backend de simulation ni le backend de lecture
  seule ne connaissent un protocole constructeur.
- Le pilotage réel lève `RealModeNotAuthorized`.
- En lecture seule, toute tentative d'écriture sur le nombre, le sélecteur ou le
  bouton est refusée par `ServiceValidationError`.
- Les tests sont exécutés sans réseau ; aucune source n'est contactée.
- Une source manquante rend le capteur indisponible, sans bloquer les autres.

## Tests

### Tests unitaires

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_core tests.test_readonly -v
```

Ces tests ne nécessitent ni Home Assistant, ni réseau, ni matériel. Ils ne
doivent pas être lancés avec `discover -s tests`, car ce mode importerait aussi
les tests d'intégration qui exigent Home Assistant.

### Tests d'intégration Home Assistant

Ils utilisent un environnement **Python 3.14** séparé et le harnais
`pytest-homeassistant-custom-component`, épinglé dans
`requirements-test.txt` :

```powershell
py -3.14 -m venv .venv-ha314
.\.venv-ha314\Scripts\python.exe -m pip install -r requirements-test.txt
$env:PYTHONPATH = (Resolve-Path '.\tools\win_stubs').Path
.\.venv-ha314\Scripts\python.exe -m pytest -q
```

Sur Linux, l'étape `PYTHONPATH` et le dossier `tools/win_stubs` ne sont pas
nécessaires. Ces stubs ne servent qu'à compenser l'absence de `fcntl` et
`resource` sous Windows ; ils ne sont jamais déployés dans Home Assistant.

Résultat du **9 décembre 2026** : **36 tests passent** avec Home Assistant
**2026.10.4** (22 unitaires, 14 d'intégration). Le harnais 2026.12 n'était pas
encore publié ; les tests devront être rejoués dès sa sortie.

## Limites connues

- **Lecture seule** : aucune commande réelle, même en mode lecture seule.
- Le mapping des huit sources correspond à l'installation LINEA avec Sunology
  **1.5.0** ; il est modifiable dans le formulaire d'options.
- Les entités Sunology absentes ou désactivées ne sont pas lues.
- Le harnais de test Home Assistant disponible le 9 décembre 2026 épingle
  **2026.10.4**, pas encore **2026.12.0**.
- Les tests Windows utilisent des stubs `fcntl` / `resource` ; la validation de
  référence se fait sous Linux via la CI.
- L'icône `brand/icon.png` est **provisoire**.
- La release 0.2.0 est publiée ; la mise à jour d'une installation existante
  via le Marketplace reste à tester.

## Publication HACS

- [x] Créer le dépôt GitHub **public** `ludovicm28/linea_sunology` avec sa
      description.
- [x] Ajouter les topics GitHub (`home-assistant`, `hacs`, `integration`,
      `sunology`, `battery`, `simulation`).
- [x] Remplacer les URL provisoires du manifeste et de ce README par l'URL
      réelle.
- [x] Renseigner `codeowners` avec le compte GitHub du mainteneur.
- [x] Vérifier que GitHub détecte bien la licence **MIT**.
- [ ] Remplacer l'icône provisoire par une icône définitive.
- [ ] Rejouer les tests avec le harnais Home Assistant **2026.12**.
- [x] Exécuter la validation HACS (action `hacs/action`, catégorie
      `integration`). Le workflow est présent dans
      `.github/workflows/validate.yml` et passe **10 contrôles sur 10**.
- [x] Publier la version 0.2.0.
- [x] Créer le tag `v0.2.0` et la release GitHub.
- [ ] Vérifier la mise à jour vers 0.2.0 via le Marketplace dans la VM isolée.

Seul avertissement restant : le manifeste n'a pas de `categories` ; il est non
bloquant pour une installation via un dépôt HACS personnalisé.

## Architecture

- `core.py` : simulation pure, résolution du mode, interfaces des backends.
- `readonly.py` : backend de lecture seule pur, conversions et valeurs absentes.
- `sources.py` : découverte des entités Sunology, lecture de l'état Home
  Assistant, validation des sources.
- `coordinator.py` : lecture périodique du backend.
- `config_flow.py` : création et options, simulation ou lecture seule.
- `entry_setup.py` : sélection du backend et configuration de l'entrée.
- `sensor.py`, `number.py`, `select.py`, `button.py` : entités des deux modes.
- `tests/test_core.py` : tests unitaires de la simulation.
- `tests/test_readonly.py` : tests unitaires de la lecture seule.
- `tests/test_integration.py` : tests d'intégration Home Assistant.

## Licence

MIT — voir [LICENSE](LICENSE).
