# Simulation V5.3

Laboratoire local Mininet/Containernet pour simuler du carpet bombing DDoS.
La topologie V5.3 actuelle est volontairement simple.

```text
replay_host -> gw -> s3 -> h1..h50
```

## Topologie

- `replay_host` : machine attaquante et hote de replay dataset.
- `gw` : gateway Linux routee entre le reseau attaquant et le reseau victimes.
- `s3` : switch cote victimes.
- `h1..h50` : victimes configurables depuis `config/topology_defaults.py`.

Reseaux :

```text
attaquant : 10.0.1.0/24
victimes  : 10.0.0.0/24
gateway attaquant : 10.0.1.254
gateway victimes  : 10.0.0.254
```

Interfaces importantes :

```text
gw-eth0 : cote replay_host
gw-eth1 : cote victimes, capture principale
hX-eth0 : capture optionnelle sur victime
```

La config actuelle cree 50 victimes et choisit 15 victimes monitorees avec une
seed fixe (`MONITORED_VICTIM_RANDOM_SEED = 53`) pour garder des executions
reproductibles.

## Prerequis

- Linux avec privileges root.
- Python 3.12.
- Mininet pour le backend `mininet`.
- Containernet, Docker et Open vSwitch pour le backend `containernet`.
- `tcpdump` pour les captures.
- `scapy` pour le trafic et le monitoring.

Installation Python conseillee :

```bash
poetry install --with netlab
```

Pour l'injection dataset CSV/Excel, prevoir aussi :

```bash
poetry add scapy pyyaml pandas openpyxl
```

Pour le replay PCAP natif :

```bash
sudo apt install tcpreplay
```

## Lancement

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

## Captures

Capture principale sur la gateway cote victimes :

```text
gw tcpdump -i gw-eth1 -w /tmp/gw_victims_v5_3.pcap
```

Capture optionnelle sur une victime :

```text
h1 tcpdump -i h1-eth0 -w /tmp/h1_v5_3.pcap
```

Commandes utiles dans la CLI :

```text
replay_host ping -c 3 10.0.0.1
replay_host traceroute -n 10.0.0.1
gw tc -s qdisc show dev gw-eth1
h1 ip route
```

## Injection Dataset

Le script attendu est :

```text
traffic_generator/dataset_injection.py
```

Verifier d'abord qu'il existe dans la version locale. S'il n'existe pas encore,
ajouter ce module avant d'utiliser les commandes ci-dessous.

Lancement depuis la CLI Mininet/Containernet :

```text
gw tcpdump -i gw-eth1 -w /tmp/gw_dataset_v5_3.pcap &
replay_host python3 src/carpet_bombing/simulations/simulation_v5_3/traffic_generator/dataset_injection.py --config src/carpet_bombing/simulations/simulation_v5_3/config/dataset_injection.yaml
```

Exemple YAML complet :

```yaml
dataset:
  mode: csv
  path: D:/Cours/EIDD/S8/Stage/DataSets/DataSet1/test_features.csv

traffic:
  interface: replay_host-eth0
  victim_prefix: 10.0.0.0/24
  victim_gateway: 10.0.0.254
  victim_count: 50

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
  rewrite_pcap: false

mapping:
  path: src/carpet_bombing/simulations/simulation_v5_3/datasets/ip_mapping_v5_3.json
```

Pour un PCAP :

```yaml
dataset:
  mode: pcap
  path: D:/Cours/EIDD/S8/Stage/DataSets/example.pcap
```

Le module dataset doit :

- utiliser `tcpreplay` en mode PCAP si disponible ;
- lire CSV/Excel avec les colonnes `timestamp`, `ip.src`, `ip.dst`, `protocol`,
  ports, `length`, `label` si presentes ;
- generer les paquets avec Scapy ;
- reecrire les destinations vers `10.0.0.1..10.0.0.50` ;
- optionnellement changer les IP sources depuis `source_pool` ;
- conserver `original_ip -> mininet_ip` dans le JSON de mapping.

## Nettoyage

Apres une interruption :

```bash
sudo mn -c
docker ps -aq --filter name=mn. | xargs -r docker rm -f
```
