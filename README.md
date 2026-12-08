# LINEA Sunology

Intégration Home Assistant personnalisée pour orchestrer les batteries
**Sunology STOREY** et les **STREAM Connect/Meter**, sans remplacer ni copier
l'intégration officielle Sunology.

> **Statut : squelette de simulation, version 0.1.0.**
> Cette version ne doit **pas** être installée sur l'installation LINEA de
> production. Elle ne contient aucun appel réseau, aucune commande constructeur
> et aucun identifiant. Le mode réel est refusé par construction.
>
> Le dépôt public est
> [ludovicm28/linea_sunology](https://github.com/ludovicm28/linea_sunology).
> La validation HACS, la publication d'une release et le test d'installation
> restent à effectuer.

## Objectif

LINEA Sunology est une couche d'orchestration au-dessus de l'intégration
officielle Sunology :

- lire les batteries STOREY et les STREAM Connect/Meter via l'intégration
  officielle, sans dupliquer son protocole ;
- exposer des entités et des commandes LINEA cohérentes ;
- fonctionner d'abord en simulation, puis en local, puis avec le cloud lorsque
  les accès seront explicitement autorisés ;
- préserver le ballon, les BYD, la Marstek, le circuit secouru et les
  automatismes Tempo.

Le squelette actuel ne fait que **simuler** : il ne se connecte encore ni à
LINEA, ni à une batterie, ni au cloud.

## État actuel

- 10 entités de simulation : 7 capteurs, 1 nombre, 1 sélecteur, 1 bouton.
- Mode réel refusé par le config flow et par le backend.
- Aucun appel réseau, aucun secret, aucune dépendance Python externe.
- 17 tests locaux : 10 tests unitaires et 7 tests d'intégration Home Assistant.
- Testé avec le harnais Home Assistant **2026.10.4** ; le harnais **2026.12**
  n'était pas encore publié le 8 décembre 2026.

## Prérequis

- Home Assistant **2026.12.0** ou plus récent (minimum déclaré dans
  `hacs.json`).
- HACS ou le Marketplace Home Assistant pour l'installation automatique.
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

- **Mode simulation** : obligatoire. Toute tentative de désactivation est
  refusée avec l'erreur `simulation_required`.
- **Intervalle de rafraîchissement** : 10 à 300 secondes, 30 secondes par
  défaut.

Une seule entrée de configuration est autorisée.

## Entités créées

| Type | Nom | Unité / valeurs |
|---|---|---|
| Capteur | SoC batterie (simulation) | % |
| Capteur | Statut batterie (simulation) | texte |
| Capteur | Puissance PV STREAM (simulation) | W |
| Capteur | Puissance réseau STREAM (simulation) | W |
| Capteur | Énergie importée STREAM (simulation) | kWh |
| Capteur | Énergie exportée STREAM (simulation) | kWh |
| Capteur | Mode simulation | `oui` / `non`, diagnostic |
| Nombre | SoC minimum (simulation) | 5 à 100 % |
| Sélecteur | Mode de travail (simulation) | `UNDEFINED`, `CLOUD_SCHEDULE`, `HUB_REMOTE`, `CUSTOM_REMOTE` |
| Bouton | Redémarrer STOREY (simulation) | incrémente un compteur local |

Aucun service personnalisé n'est enregistré. Les entités utilisent uniquement
les services standards Home Assistant (`number.set_value`,
`select.select_option`, `button.press`).

## Sécurité

- Aucun secret, mot de passe, jeton ou identifiant de connexion dans le dépôt.
- Aucune commande réelle : le backend de simulation ne connaît aucun protocole
  constructeur.
- Le mode réel lève `RealModeNotAuthorized`.
- Les valeurs affichées sont fictives et ne représentent pas l'état réel des
  batteries.
- Les tests sont exécutés sans réseau ; `pytest-socket` bloque les connexions.

## Tests

### Tests unitaires du backend

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_core -v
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

Résultat du **8 décembre 2026** : **17 tests passent** avec Home Assistant
**2026.10.4**. Le harnais 2026.12 n'était pas encore publié ; les tests devront
être rejoués dès sa sortie.

## Limites connues

- **Simulation uniquement** : aucune lecture réelle, aucune commande réelle.
- Le mapping exact des commandes réelles (`minSoc`, `workingMode`, `setPower`,
  redémarrage STOREY) reste à valider en Phase 3.
- Le harnais de test Home Assistant disponible le 8 décembre 2026 épingle
  **2026.10.4**, pas encore **2026.12.0**.
- Les tests Windows utilisent des stubs `fcntl` / `resource` et un
  contournement du self-pipe asyncio ; la validation de référence devra être
  refaite sous Linux.
- L'icône `brand/icon.png` est **provisoire**.
- Aucune release ni aucun tag n'est encore publié : l'installation se fait via
  un dépôt HACS personnalisé.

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
- [ ] Rejouer les 17 tests avec le harnais Home Assistant **2026.12**.
- [x] Exécuter la validation HACS (action `hacs/action`, catégorie
      `integration`). Le workflow est présent dans
      `.github/workflows/validate.yml` et passe **10 contrôles sur 10**.
- [ ] Décider si la version 0.1.0 de simulation doit être publiée, ou attendre
      la validation des commandes réelles.
- [ ] Créer le tag et la release GitHub.

Seul avertissement restant : le manifeste n'a pas de `categories` ; il est non
bloquant pour une installation via un dépôt HACS personnalisé.

## Architecture

- `core.py` : backend de simulation pur, testable sans Home Assistant.
- `coordinator.py` : lecture périodique du backend.
- `config_flow.py` : création d'une entrée, simulation obligatoire.
- `entry_setup.py` : configuration et déchargement de l'entrée.
- `sensor.py`, `number.py`, `select.py`, `button.py` : entités de simulation.
- `tests/test_core.py` : tests unitaires du backend.
- `tests/test_integration.py` : tests d'intégration Home Assistant.

## Licence

MIT — voir [LICENSE](LICENSE).
