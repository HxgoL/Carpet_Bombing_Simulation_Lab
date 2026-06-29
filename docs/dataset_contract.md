# Contrat de dataset

Ce document décrit le pipeline dataset utilisé pour la détection du carpet
bombing. Les fichiers CSV de données sont locaux et ne sont pas versionnés.

## Pipeline

```text
CICDDoS2019 CSV
    -> data/raw/base_sample.csv
    -> génération de scénarios carpet bombing
    -> agrégation par fenêtres de 60 secondes
    -> train / validation / test
```

Le projet n'utilise plus Mininet ou Docker pour produire les données
d'entraînement.

## Dataset de base

`data/raw/base_sample.csv` contient :

- 50 000 flows CICDDoS2019 portant le label `BENIGN` ;
- 50 000 flows CICDDoS2019 portant le label `UDP` ;
- 89 colonnes, dont les features CICFlowMeter d'origine ;
- `binary_label`, égal à `BENIGN` ou `ATTACK` ;
- `source_file`, qui indique le fichier CICDDoS2019 d'origine.

Ce fichier sert uniquement de matière première. Il n'est pas utilisé directement
pour entraîner le modèle.

## Séparation des données

Les flows sources sont séparés avant la génération des scénarios :

```text
train       70 %
validation  15 %
test        15 %
```

La séparation est stratifiée par `binary_label`. Un identifiant interne garantit
qu'un flow source n'appartient qu'à un seul groupe. Cette règle empêche qu'un
même flow CICDDoS2019 soit utilisé dans un scénario d'entraînement et dans un
scénario de test.

## Génération des scénarios

Chaque scénario dure 60 minutes et utilise le préfixe victime `10.20.1.0/24`.
Les paramètres suivants varient automatiquement :

- 32, 64 ou 128 sources d'attaque ;
- 8, 16 ou 32 victimes simultanées ;
- rotation des victimes toutes les 120, 300 ou 600 secondes ;
- attaque d'une durée de 600 à 1 800 secondes ;
- intensité égale à 0,5, 1 ou 2 fois le nombre de flows bénins ;
- 8 ou 16 serveurs bénins stables.

Les labels sont générés depuis le scénario connu :

```text
BENIGN
CARPET_BOMBING
```

## Fenêtres temporelles

Les flows sont agrégés par fenêtres de 60 secondes. Les fenêtres sans trafic
sont conservées avec des valeurs nulles. Chaque scénario produit exactement 60
lignes.

Les features observables utilisables par le modèle sont :

```text
flow_count
packet_count
byte_count
flows_per_second
packets_per_second
bytes_per_second
unique_source_count
unique_destination_count
source_destination_pair_count
destination_entropy
flows_per_destination_mean
flows_per_destination_std
flows_per_destination_max
source_fanout_mean
source_fanout_max
new_destination_count
removed_destination_count
destination_jaccard_previous
udp_flow_count
udp_flow_ratio
```

La cible est la colonne `scenario_label`.

## Colonnes interdites comme features

Les colonnes suivantes servent à l'audit et à la séparation des données. Elles
ne doivent pas être données au modèle :

```text
scenario_id
dataset_split
window_id
window_start
window_end
scenario_seed
scenario_attacker_count
scenario_victims_per_rotation
scenario_benign_server_count
scenario_rotation_seconds
scenario_attack_start_seconds
scenario_attack_end_seconds
scenario_benign_flow_count
scenario_attack_flow_count
scenario_attack_intensity
window_seconds
```

Ces colonnes décrivent directement la construction du scénario et pourraient
provoquer une fuite de données.

## Fichiers finaux

```text
data/processed/train_features.csv
data/processed/validation_features.csv
data/processed/test_features.csv
```

Le dataset final contient 100 scénarios et 6 000 fenêtres :

```text
train       70 scénarios / 4 200 fenêtres
validation  15 scénarios /   900 fenêtres
test        15 scénarios /   900 fenêtres
```

Il contient 4 215 fenêtres `BENIGN` et 1 785 fenêtres `CARPET_BOMBING`, sans
valeur manquante ou infinie.

Le script de génération peut aussi produire un fichier combiné
`data/processed/multi_scenario_features.csv`, mais il est redondant avec les
trois fichiers séparés et n'est pas nécessaire pour l'entraînement.

## Reproductibilité

Le dataset est généré avec une graine aléatoire fixe. Le code, les paramètres et
la documentation doivent suffire à reproduire les fichiers. Les CSV bruts et
générés restent ignorés par Git.
