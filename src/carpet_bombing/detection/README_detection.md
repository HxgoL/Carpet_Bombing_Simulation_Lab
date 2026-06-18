# Victim Detection Model

Ce module contient le premier prototype du second modèle pour la détection
carpet bombing DDoS. Son rôle n'est pas de classifier tout le scénario de
trafic, mais de donner un score à chaque IP destination afin d'identifier les
IP probablement victimes pendant une attaque.

Le modèle utilise une ligne par IP destination et par fenêtre temporelle, puis
prédit :

```text
label_is_victim = 0 ou 1
```

Avec :

- 0 = IP non victime
- 1 = IP victime

Il retourne aussi un `attack_score` par `dst_ip`, trié de l'IP la plus suspecte
à la moins suspecte. `attack_score` est un score de suspicion compris entre 0
et 1.

## Dataset Mock

Le prototype actuel utilise un mock dataset. Il inclut du trafic normal, du
trafic proche d'un flash crowd, du DDoS mono-cible, des attaques low-rate, du
carpet bombing classique et du carpet bombing plus discret.

Ce dataset est conçu pour être plus réaliste qu'un jeu de données parfaitement
séparable : il ajoute du bruit, des chevauchements entre valeurs normales et
valeurs d'attaque, des faux positifs réalistes et plusieurs tailles de fenêtres
temporelles.

Ce mock dataset n'est pas une preuve de performance réelle. Son objectif est de
valider le pipeline du modèle et de préparer l'intégration du vrai dataset.

## Fenêtres temporelles

Le dataset est construit autour de fenêtres temporelles, car le carpet bombing
s'observe sur de courtes périodes de trafic agrégé. Une IP destination peut
sembler normale si elle est observée isolément, mais devenir suspecte quand son
trafic est agrégé sur une fenêtre.

Le prototype évalue trois tailles de fenêtres :

- 30 secondes
- 60 secondes
- 120 secondes

Cela permet d'estimer la sensibilité du modèle à la durée d'agrégation choisie.

## Split par scénario

Les données d'entraînement et de test sont séparées par `scenario_id`, et non
par un split aléatoire ligne par ligne. C'est important, car les lignes d'un
même scénario sont corrélées.

Un split aléatoire par ligne ferait fuiter des patterns propres à un scénario
dans le train et le test, ce qui donnerait des métriques trop optimistes. Le
split par scénario donne une estimation plus honnête du comportement du modèle
sur des situations non vues.

## Modèles Comparés

Le prototype compare :

- `RandomForestClassifier`
- `LogisticRegression`
- `DecisionTreeClassifier`

Random Forest est la baseline principale, car il fonctionne bien sur des
données tabulaires, capture des relations non linéaires, tolère des features à
échelles différentes sans prétraitement lourd et fournit des importances de
features utiles pour l'interprétation.

Logistic Regression et Decision Tree servent de références plus simples.

Le choix final ne repose pas uniquement sur l'accuracy, mais aussi sur le
compromis entre precision, recall et f1-score.

## Lancement

Depuis la racine du dépôt :

```bash
poetry run python -m carpet_bombing.detection.run_victim_detection_mock
```

Le script génère le mock dataset, entraîne les modèles, affiche les métriques,
compare les modèles, évalue les résultats par taille de fenêtre et affiche les
IP victimes les plus suspectes pour une fenêtre de test.
