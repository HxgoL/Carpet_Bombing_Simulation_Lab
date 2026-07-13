# Carpet Bombing Simulation Lab

Plateforme experimentale locale pour simuler, caracteriser, detecter et
mitiger des attaques DDoS de type carpet bombing.

Le projet contient plusieurs generations de simulations. La version active pour
le laboratoire Mininet/Containernet simple est :

```text
src/carpet_bombing/simulations/simulation_v5_3/
```

## Structure

```text
src/carpet_bombing/
+-- characterization/        extraction et analyse de caracteristiques
+-- mitigation/              logique de mitigation
+-- simulations/             laboratoires reseau
|   +-- simulation_v5_3/     topologie simple actuelle
+-- ui/                      interfaces et visualisation
```

La simulation V5.3 utilise la topologie logique suivante :

```text
replay_host -> gw -> s3 -> h1..h50
```

`replay_host` sert a lancer les attaques et le replay de datasets PCAP, CSV ou
Excel. `gw` route entre le reseau attaquant et le reseau victimes. La capture
principale se fait sur `gw-eth1`, cote victimes.

## Prerequis

- Python 3.12
- Poetry 2.x
- Linux ou WSL pour Mininet, Containernet et les outils reseau
- `tcpdump` pour les captures
- `tcpreplay` optionnel pour le replay PCAP brut

Outils systeme utiles sous Ubuntu/WSL :

```bash
sudo apt update
sudo apt install mininet openvswitch-switch tcpdump tshark tcpreplay iperf3
```

Pour Containernet, Docker et le fork Containernet sont aussi requis.

## Installation Python

Depuis la racine du depot :

```bash
poetry install
```

Sous WSL, si le depot est sur un disque monte depuis Windows, eviter de mettre
le venv Poetry dans le dossier du projet. Windows et WSL peuvent sinon alterner
entre `.venv/Scripts` et `.venv/bin`, puis Poetry annonce un environnement
casse. Configurer Poetry cote WSL pour utiliser un venv externe :

```bash
poetry config virtualenvs.in-project false
poetry config virtualenvs.path ~/.cache/pypoetry/virtualenvs
```

Le venv doit ressembler a un chemin utilisateur generique :

```text
~/.cache/pypoetry/virtualenvs/.../bin/python
```

Pour installer aussi le backend Containernet optionnel :

```bash
poetry install --with netlab
```

Verifier l'environnement :

```bash
poetry env info --executable
poetry run python -c "import yaml, scapy, pandas, pytest; print('deps ok')"
```

## Tests

Lancer toute la suite :

```bash
poetry run pytest
```

Lancer uniquement les tests V5.3 :

```bash
poetry run pytest tests/simulation_v5_3 -v
```

Les tests systeme qui demarrent reellement Mininet ou Containernet doivent etre
lances sur une machine Linux compatible, avec les privileges necessaires.

## Simulation V5.3

Documentation detaillee :

```text
src/carpet_bombing/simulations/simulation_v5_3/README.md
```

Lancement Mininet interactif :

```bash
VENV_PYTHON="$(poetry env info --executable)"
sudo env PATH="$PATH" "$VENV_PYTHON" \
  src/carpet_bombing/simulations/simulation_v5_3/main.py \
  --backend mininet
```

Injection dataset depuis la CLI Mininet :

```text
gw tcpdump -i gw-eth1 -w /tmp/gw_dataset_v5_3.pcap &
replay_host <venv-python> src/carpet_bombing/simulations/simulation_v5_3/traffic_generator/dataset_injection --config src/carpet_bombing/simulations/simulation_v5_3/config/dataset_injection.yaml
```

Remplacer `<venv-python>` par le chemin retourne par :

```bash
poetry env info --executable
```

## Donnees

Les gros datasets et captures PCAP ne sont pas versionnes. Le fichier
`simulation_v5_3/config/dataset_injection.yaml` pointe par defaut vers :

```text
src/carpet_bombing/simulations/simulation_v5_3/datasets/Portmap.csv
```

Copier le CSV a cet emplacement ou adapter `dataset.path` dans le YAML. Le
chemin est resolu relativement au fichier YAML ; un chemin absolu, `~` et les
variables d'environnement sont egalement acceptes.

Le convertisseur `datasets/pcap_to_packet_csv.py` n'utilise plus de dossier
local implicite. Ses deux entrees doivent etre donnees explicitement avec
`--normal-pcap` et `--attack-pcap`.
