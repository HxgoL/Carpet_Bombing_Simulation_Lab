# Rapport dataset carpet bombing

## Objectif

Le dataset CICDDoS2019 disponible localement contient plus de 20 millions de
flux et occupe environ 8 Go. Il est fortement déséquilibré : les flux d'attaque
sont très majoritaires, tandis qu'environ 57 000 flux portent le label
`BENIGN`. Traiter l'intégralité de ces données dès le début rendrait les essais
lents et compliquerait la validation du scénario de carpet bombing.

## Démarche retenue

Un dataset de travail réduit et équilibré a été constitué à partir des fichiers
CSV du 3 novembre 2018. Il contient :

- 50 000 flux portant le label original `BENIGN` ;
- 50 000 flux portant le label original `UDP` ;
- les features CICFlowMeter d'origine ;
- le nom du fichier source dans la colonne `source_file` ;
- un label binaire `BENIGN` ou `ATTACK` dans `binary_label`.

Le fichier obtenu, `data/raw/base_sample.csv`, contient exactement 100 000
lignes et 89 colonnes pour une taille d'environ 49 Mo. Après validation de ce
fichier, les CSV bruts locaux représentant environ 8 Go ont été supprimés afin
de réduire l'espace occupé par le projet.

L'attaque UDP a été choisie comme premier cas d'étude, car elle représente un
trafic volumétrique adapté à la construction d'un scénario de carpet bombing.
Les autres familles d'attaque pourront être ajoutées après validation du
pipeline.

## Méthode d'échantillonnage

Les fichiers sont lus par blocs afin de ne jamais charger les 8 Go en mémoire.
Un échantillonnage aléatoire reproductible est appliqué avec une graine fixe.
Cette méthode permet de sélectionner des flux provenant de l'ensemble des
fichiers et de reconstruire exactement le même dataset lors d'une nouvelle
exécution.

Le dataset de sortie est volontairement équilibré à 50/50 pour la phase de
prototypage. Cet équilibre simplifie l'évaluation initiale, mais ne représente
pas la fréquence réelle des attaques sur un réseau. Les expériences finales
devront aussi être réalisées avec des distributions plus réalistes.

Un contrôle de qualité a détecté 3 154 valeurs infinies et 40 valeurs manquantes
dans les colonnes numériques. Ces valeurs proviennent des calculs CICFlowMeter,
par exemple lorsqu'un débit est calculé sur une durée nulle. Elles seront
remplacées ou imputées explicitement pendant l'étape de prétraitement du modèle,
afin que cette décision reste documentée et reproductible.

## Étape suivante

Les flux UDP sélectionnés serviront de matière première pour générer le scénario
de carpet bombing. Le scénario modifiera les adresses de destination et les
timestamps, distribuera les flux sur plusieurs victimes d'un même préfixe et
fera varier les victimes au cours du temps. Les flux d'attaque seront ensuite
mélangés aux flux bénins avant une agrégation par serveur et par fenêtre
temporelle. Les labels finaux seront produits à partir du scénario connu et non
déduits uniquement des labels CICDDoS2019.

## Génération du premier scénario carpet bombing

Un premier scénario reproductible d'une durée totale de 60 minutes a été généré
à partir du dataset équilibré. Les 50 000 flux bénins ont été répartis sur toute
la chronologie. Les 50 000 flux UDP ont été placés entre la quinzième et la
quarante-cinquième minute afin de conserver une période bénigne avant et après
l'attaque.

Les adresses sources des flux d'attaque ont été distribuées sur 128 adresses du
préfixe documentaire `198.51.100.0/24`. Les destinations appartiennent au
préfixe victime `10.20.1.0/24`. Pendant l'attaque, un groupe de 32 victimes est
actif pendant cinq minutes, puis il est remplacé par un nouveau groupe. Six
rotations sont ainsi produites, soit 192 victimes distinctes sur l'ensemble du
scénario.

Les adresses et timestamps d'origine sont conservés dans des colonnes dédiées.
Pour éviter que le modèle apprenne simplement que le préfixe victime correspond
à une attaque, les flux bénins sont également dirigés vers 16 serveurs stables
du réseau `10.20.1.0/24`. Les labels du scénario sont générés à partir de la
procédure connue : `BENIGN` pour le trafic légitime et `CARPET_BOMBING` pour les
flux injectés. Le fichier produit contient 100 000 lignes, 98 colonnes et occupe
environ 60 Mo.

## Agrégation par fenêtres temporelles

Le carpet bombing est difficile à identifier à partir d'un flow isolé. Son
comportement apparaît lorsque plusieurs flows sont observés ensemble sur un
préfixe réseau. Les 100 000 flows du scénario ont donc été regroupés dans des
fenêtres de 60 secondes.

Pour chaque fenêtre, des caractéristiques ont été calculées : nombre de flows,
paquets et octets, débits, nombre de sources et de destinations distinctes,
nombre de couples source-destination, entropie des destinations, fanout moyen et
maximal des sources, proportion de trafic UDP et changement des destinations
par rapport à la fenêtre précédente. Les compteurs construits à partir du label
d'attaque ne sont pas utilisés comme features afin d'éviter une fuite de
données.

Le fichier `data/processed/windowed_features.csv` contient 60 fenêtres : 30
fenêtres `BENIGN` et 30 fenêtres `CARPET_BOMBING`. Les fenêtres bénignes
contiennent en moyenne 16 destinations distinctes, contre 48 pendant l'attaque.
Les rotations de 32 victimes sont visibles aux minutes 15, 20, 25, 30, 35 et
40. Le fichier ne contient aucune valeur numérique infinie ou manquante.

Ce premier résultat valide la chaîne de génération et d'agrégation. Cependant,
60 observations ne suffisent pas pour entraîner un modèle robuste. Plusieurs
scénarios devront ensuite être générés avec des durées, intensités, nombres de
victimes et graines aléatoires différents.

## Construction du dataset multi-scénarios

Afin d'obtenir suffisamment d'observations et d'éviter les fuites de données,
les flows sources ont été séparés avant toute transformation : 70 % pour
l'entraînement, 15 % pour la validation et 15 % pour le test. La séparation est
stratifiée afin de conserver la même proportion de flows bénins et UDP dans
chaque groupe. Un flow source ne peut appartenir qu'à un seul groupe, même si
ses adresses et son timestamp sont ensuite modifiés.

Cent scénarios indépendants ont été générés : 70 pour l'entraînement, 15 pour la
validation et 15 pour le test. Le nombre d'attaquants varie entre 32, 64 et 128,
le nombre de victimes simultanées entre 8, 16 et 32, et la rotation des victimes
entre 120, 300 et 600 secondes. La durée et l'intensité de l'attaque varient
également. Les scénarios intermédiaires ne sont pas enregistrés : ils sont
directement agrégés afin de limiter l'espace disque utilisé.

Le dataset final contient 6 000 fenêtres temporelles, soit 4 200 pour
l'entraînement, 900 pour la validation et 900 pour le test. Parmi elles, 4 215
sont bénignes et 1 785 contiennent une attaque carpet bombing. Chaque scénario
produit exactement 60 fenêtres. Les fichiers ne contiennent aucune valeur
manquante ou infinie.

Les paramètres de génération sont conservés comme métadonnées pour assurer la
traçabilité des expériences, mais ils seront exclus des variables données au
modèle. L'apprentissage utilisera uniquement les caractéristiques réseau
observables calculées à partir des flows.
