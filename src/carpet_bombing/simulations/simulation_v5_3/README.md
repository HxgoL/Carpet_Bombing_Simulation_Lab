# Simulation V5.3

Laboratoire local Mininet/Containernet pour simuler du carpet bombing DDoS.
La V5.3 actuelle utilise une topologie volontairement simple et lisible.

```text
replay_host -> gw -> s3 -> h1..h50
```

## Objectif

- creer un environnement local autorise pour etudier du carpet bombing DDoS ;
- router le trafic via une gateway Linux monitorable ;
- capturer le trafic principal sur l'interface gateway cote victimes ;
- rejouer du trafic depuis PCAP, CSV ou Excel ;
- spoof optionnel des IP sources pour simuler un pool de botnets ;
- conserver un mapping JSON `original_ip -> mininet_ip`.

## Topologie

Noeuds :

```text
replay_host : attaquant et hote de replay dataset
gw          : gateway Linux avec routage IPv4
s_attack    : switch cote attaquant
s3          : switch cote victimes
h1..h50     : victimes configurables
```

Reseaux :

```text
attaquant : 10.0.1.0/24
victimes  : 10.0.0.0/24
gw cote attaquant : 10.0.1.254
gw cote victimes  : 10.0.0.254
```

Interfaces importantes :

```text
gw-eth0 : cote replay_host
gw-eth1 : cote victimes, capture principale
rh-eth0 : interface courte de replay_host pour l'emission dataset
hX-eth0 : capture optionnelle sur victime
```

La configuration actuelle est dans :

```text
config/topology_defaults.py
```

Valeurs actuelles :

```text
victimes actives       : 50
victimes monitorees    : 15
seed monitoring sample : 53
prefixe cible          : 10.0.0.0/24
monitor prefixe        : gw sur gw-eth1
```

## Architecture du code

```text
simulation_v5_3/
+-- main.py
+-- application/              orchestration independante Mininet/Containernet
+-- config/                   constantes et factory de configuration
+-- domain/                   modeles purs
+-- infrastructure/
|   +-- mininet/              backend Mininet
|   +-- containernet/         backend Containernet
|   +-- docker/               image FastAPI pour victimes Docker
+-- monitoring/               host_monitor et prefix_monitor
+-- services/fastapi_server/  service embarque dans les victimes Containernet
+-- traffic_generator/        trafic normal, attaques et injection dataset
+-- pcaps/                    captures generees localement
```

Le module d'injection dataset est decoupe en couches :

```text
traffic_generator/dataset_injection/
+-- presentation/             CLI
+-- application/              cas d'utilisation d'injection
+-- domain/                   modeles, adressage, mapping pur
+-- infrastructure/           YAML, CSV/Excel, Scapy, tcpreplay, JSON
```

## Prerequis

Communs :

- Linux ou WSL ;
- Python 3.12 ;
- privileges root pour Mininet/Containernet ;
- `tcpdump` pour les captures ;
- `scapy`, `pyyaml`, `pandas` pour l'injection dataset.

Backend Mininet :

- Mininet ;
- Open vSwitch.

Backend Containernet :

- Docker ;
- Containernet ;
- Open vSwitch.

Installation Python depuis la racine du depot :

```bash
poetry install
```

Sous WSL, garder le venv hors du depot evite les environnements casses quand le
projet est sur un disque monte depuis Windows. Configurer Poetry cote WSL :

```bash
poetry config virtualenvs.in-project false
poetry config virtualenvs.path ~/.cache/pypoetry/virtualenvs
```

Le chemin retourne par `poetry env info --executable` doit donc pointer vers
`~/.cache/pypoetry/virtualenvs/.../bin/python`, pas vers `.venv/`.

Avec le backend Containernet optionnel :

```bash
poetry install --with netlab
```

Outils systeme utiles :

```bash
sudo apt install mininet openvswitch-switch tcpdump tshark tcpreplay iperf3
```

Si le backend `mininet` est fourni par le paquet Ubuntu `mininet`, le code
ajoute automatiquement `/usr/lib/python3/dist-packages` au `sys.path` lorsque le
venv Poetry ne voit pas le module Python `mininet`.

Pour le backend `containernet`, installer le groupe Poetry optionnel reste
necessaire :

```bash
poetry install --with netlab
```

## Lancer la simulation

Depuis la racine du depot :

```bash
VENV_PYTHON="$(poetry env info --executable)"
unset PYTHONPATH
```

Mininet interactif :

```bash
sudo env PATH="$PATH" "$VENV_PYTHON" \
  src/carpet_bombing/simulations/simulation_v5_3/main.py \
  --backend mininet
```

Containernet interactif :

```bash
sudo env PATH="$PATH" "$VENV_PYTHON" \
  src/carpet_bombing/simulations/simulation_v5_3/main.py \
  --backend containernet
```

Scenario carpet automatique :

```bash
sudo env PATH="$PATH" "$VENV_PYTHON" \
  src/carpet_bombing/simulations/simulation_v5_3/main.py \
  --backend mininet \
  --auto-scenario carpet \
  --duration 45 \
  --attack-duration 30 \
  --warmup 5 \
  --pps 120 \
  --protocol mixed \
  --fragment-mode manual
```

Options principales :

```text
--backend          mininet | containernet
--auto-scenario    normal | single_target | carpet
--duration         duree totale du scenario
--attack-duration  duree de l'attaque
--warmup           trafic normal avant attaque
--pps              paquets par seconde
--protocol         icmp | udp | tcp_syn | dns_amp | mixed
--fragment-mode    manual | auto | none
```

## Captures

Dans la CLI Mininet/Containernet :

```text
gw tcpdump -i gw-eth1 -w /tmp/gw_victims_v5_3.pcap &
h1 tcpdump -i h1-eth0 -w /tmp/h1_v5_3.pcap &
```

Commandes utiles :

```text
nodes
replay_host ping -c 3 10.0.0.1
replay_host traceroute -n 10.0.0.1
gw tc -s qdisc show dev gw-eth1
h1 ip route
```

La topologie V5.3 actuelle n'a pas de noeud `a1`. L'attaquant s'appelle
`replay_host`.

Avec le backend `mininet`, les victimes sont de simples hotes reseau. Les
endpoints HTTP FastAPI, par exemple `curl http://10.0.0.1:8000/health`, sont
disponibles seulement avec le backend `containernet`.

## Injection Dataset

Configuration :

```text
config/dataset_injection.yaml
```

Point d'entree :

```text
traffic_generator/dataset_injection/
```

Lancement depuis la CLI Mininet/Containernet :

```text
gw tcpdump -i gw-eth1 -w /tmp/gw_dataset_v5_3.pcap &
replay_host <venv-python> src/carpet_bombing/simulations/simulation_v5_3/traffic_generator/dataset_injection --config src/carpet_bombing/simulations/simulation_v5_3/config/dataset_injection.yaml
```

`<venv-python>` est le chemin retourne par :

```bash
poetry env info --executable
```

Sur une machine Linux, il ressemble souvent a :

```text
~/.cache/pypoetry/virtualenvs/.../bin/python
```

Le YAML fourni pointe par defaut vers le dossier de datasets de V5.3 :

```text
../datasets/Portmap.csv
```

Ce chemin est relatif a `config/dataset_injection.yaml` et suppose :

```text
src/carpet_bombing/simulations/simulation_v5_3/
+-- config/
|   +-- dataset_injection.yaml
+-- datasets/
    +-- Portmap.csv
```

Le CSV est ignore par Git : il faut le copier a cet emplacement ou adapter
`dataset.path` si le dataset est ailleurs. Les chemins absolus, `~` et les
variables d'environnement sont acceptes.

Extrait de configuration :

```yaml
dataset:
  mode: csv
  path: ../datasets/Portmap.csv

traffic:
  interface: rh-eth0
  victim_prefix: 10.0.0.0/24
  victim_gateway: 10.0.0.254
  victim_count: 50
  victim_ips: []

  spoof_sources: true
  source_pool: 192.0.2.10-192.0.2.250

  pps: 100
  max_packets: 1000
  preserve_timing: false
  speedup: 10.0

  default_src_ip: 10.0.1.1
  default_src_port: 40000
  default_dst_port: 8000
  default_protocol: udp
  max_payload_bytes: 1200

  use_tcpreplay: true
  rewrite_destinations: true

mapping:
  path: ../datasets/ip_mapping_v5_3.json
```

Modes supportes :

```text
pcap  : replay PCAP avec tcpreplay si possible, sinon Scapy
csv   : lecture streaming CSV puis generation Scapy
excel : lecture via pandas puis generation Scapy
```

Regles importantes :

- `rewrite_destinations: true` reecrit les destinations vers les victimes
  Mininet et force le replay Scapy.
- `rewrite_destinations: false` autorise le PCAP brut via `tcpreplay`.
- `spoof_sources: true` choisit les sources dans `source_pool`.
- le mapping `original_ip -> mininet_ip` est ecrit dans `mapping.path`.

Colonnes CSV/Excel reconnues si presentes :

```text
timestamp / time / FlowStartTime / StartTime
Source IP / ip.src / src_ip
Destination IP / ip.dst / dst_ip
Protocol
Source Port
Destination Port
Length ou champs proches CICDDoS
Label
```

`DataSet1/test_features.csv` n'est pas un bon fichier de replay direct : il
contient des features agregees par fenetre, pas des IP source/destination par
flux ou paquet.

## Tests

Depuis la racine du depot :

```bash
poetry run pytest
```

Tests V5.3 seuls :

```bash
poetry run pytest tests/simulation_v5_3 -v
```

Derniere verification locale :

```text
30 passed
```

## Nettoyage

Apres une interruption :

```bash
sudo mn -c
docker ps -aq --filter name=mn. | xargs -r docker rm -f
```
