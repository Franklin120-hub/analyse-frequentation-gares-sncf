# Analyse de la fréquentation des gares SNCF (2015–2024)

Projet individuel de Bachelor 2 Data & Business Intelligence de **Franklin Donald Tchinda Goula**, Nexa Digital School. Railia Conseil et la région cliente sont un contexte professionnel **fictif** ; il ne s’agit pas d’une étude commanditée ni d’une recommandation réelle d’investissement.

Profil : [LinkedIn](https://www.linkedin.com/in/franklin-donald-tchinda-goula-12a237337)

## Résultats clés / Contrôles qualité

Les chiffres de contrôle ci-dessous sont ceux de l’exécution communiquée pour les exports étudiés ; les CSV sources ne sont pas inclus dans le dépôt, donc la reproduction exige de télécharger une édition correspondante et d’en noter la date/version.

- `frequentation-gares.csv` : **3 021 lignes × 27 colonnes** ; `gares-de-voyageurs.csv` : **2 782 lignes × 7 colonnes**.
- Après mise au format long : **30 210 lignes gare × année** avant dédoublonnage ; **0 doublon strict** supprimé ; **0 valeur négative** détectée ; **30 210 lignes après nettoyage**.
- Valeurs voyageurs manquantes : **0 avant la jointure et 0 après nettoyage** ; le champ `voyageurs_manquant` est présent et aucune ligne n’est signalée.
- **3 021 identifiants UIC distincts**. Le taux de rattachement régional est **91,8 %** (proportion de lignes avec une région non nulle) ; ce chiffre **ne mesure pas** la réussite ou la qualité de la jointure au référentiel.
- **632 gares** sont en baisse entre 2019 et 2024 lorsque les deux années sont présentes, comparaison effectuée par UIC. Prudence : des cas du classement affichent `voyageurs_2024 = 0` et parfois `nom_gare = nan` (nom manquant après la jointure). Un zéro peut correspondre à une fermeture, à une absence de comptage ou à une lacune de données ; il ne prouve aucune de ces explications. Vérifier les cas avant toute interprétation ou décision d’investissement ; exclure les cas 2024 = 0 d’une liste prioritaire des déclins ou les isoler explicitement.
- Exemple de croissance affichée : Baillargues, UIC 87773457, **+192,2 %** (2019–2024). Le notebook 04 groupe par `nom_gare`, tandis que les requêtes SQL et les contrôles de déclins comparent par UIC : les classements ne sont donc pas strictement comparables et les noms ne sont pas des clés uniques.

## Sources, licence et attribution

- [Fréquentation en gares — SNCF Open Data](https://ressources.data.sncf.com/explore/dataset/frequentation-gares/)
- [Gares de voyageurs — SNCF Open Data](https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/)

Les jeux sont mis à disposition sous licence **Open Database License (ODbL)**. Attribution à conserver : « Contient des informations issues des jeux “Fréquentation en gares” et “Gares de voyageurs” de SNCF Gares & Connexions, mises à disposition sous licence Open Database License (ODbL). » [Texte ODbL v1.0](https://opendatacommons.org/licenses/odbl/1-0/).

Télécharger les exports CSV des deux fiches ci-dessus et les placer sous les noms `frequentation-gares.csv` et `gares-de-voyageurs.csv` dans `data_raw/`. Noter la date et l’édition des fichiers : les sources peuvent être mises à jour. Voir [`data/README.md`](data/README.md). Les données ne sont pas redistribuées ici.

## Installation et reproduction

Depuis la **racine du dépôt**, les scripts gardent leurs chemins relatifs (`data_raw/` et `data_clean/`) : le pipeline 01 lit les CSV à la racine, crée/alimente `data_clean/`, et le script 03 y lit la base et écrit les graphiques. Le module `departements_regions.py` reste dans `src/` avec le script 01. Lancer les commandes depuis la racine, sans faire `cd src`, afin que les chemins de données restent valides.

```bash
python -m pip install -r requirements.txt
# déposer les deux CSV dans data_raw/
python src/01_exploration_nettoyage.py
python src/cellule_verification.py
python src/03_analyse_visualisation.py
```

Les fichiers SQL sont dans `sql/`. Depuis la racine, avec le client SQLite installé :

```bash
sqlite3 data_clean/gares_frequentation.db
.read sql/02_analyse_sql.sql
```

Pour le notebook `notebooks/04_chiffres_rapport.ipynb`, lancer Jupyter depuis la racine du dépôt et conserver la racine comme répertoire de travail du noyau afin que ses chemins relatifs `data_clean/` fonctionnent. Le dépôt n’inclut pas les CSV ni la base générée. Les versions des bibliothèques sont listées dans `requirements.txt`.

**Note concernant le déplacement dans `src/` :** les scripts utilisent des chemins relatifs au répertoire de travail, et non au chemin du fichier Python. Depuis la racine, `python src/01_exploration_nettoyage.py` et les commandes ci-dessus ne devraient pas casser les chemins ; en lançant les scripts depuis `src/`, ils chercheraient à tort `src/data_raw/` et `src/data_clean/`. Il faut également garder `departements_regions.py` à côté du script 01. Les scripts fournis n’ont pas été modifiés.

## Structure du dépôt

```text
.
├── data/README.md                 # téléchargement des CSV, non inclus
├── data_raw/                      # à créer localement; ignoré par Git
├── data_clean/                    # sorties produites localement
├── figures/                       # cinq graphiques du rapport
├── notebooks/04_chiffres_rapport.ipynb
├── reports/                       # rapport Word et PDF
├── sql/02_analyse_sql.sql
├── src/
│   ├── 01_exploration_nettoyage.py
│   ├── 03_analyse_visualisation.py
│   ├── departements_regions.py
│   └── cellule_verification.py
├── .gitignore
└── requirements.txt
```

## Visualisations

### Évolution de la fréquentation nationale (2015-2024)
![Évolution nationale](figures/fig1_evolution_nationale.png)

### Top régions en 2024
![Top régions 2024](figures/fig2_top_regions_2024.png)

### Distribution des gares
![Distribution des gares](figures/fig3_distribution_gares.png)

### Impact du Covid-19
![Impact Covid](figures/fig4_impact_covid.png)

### Top 15 des gares en croissance
![Top 15 croissance](figures/fig5_top15_croissance.png)

## Limites

- Certaines gares affichent 0 voyageur en 2024 (-100 %) et un nom manquant : il s'agit probablement de gares fermées ou de lignes sans correspondance dans les données. Elles n'ont pas été exclues de l'analyse.
- Les chiffres proviennent de l'exécution des scripts sur les données publiques SNCF (licence ODbL), non incluses dans le dépôt.

## Limites d’interprétation

Les volumes sont annuels et peuvent inclure des extrapolations documentées par la source, notamment en Île-de-France. Le taux régional ne certifie pas la qualité des jointures UIC. Les comparaisons de baisse par UIC et de croissance par nom de gare ont des clés de regroupement différentes. Les baisses à zéro en 2024 nécessitent une vérification indépendante. Le projet est descriptif, dans un contexte fictif, sans coûts, capacité, données socio-économiques ni arbitrage budgétaire réel.
