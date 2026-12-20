"""
03_analyse_visualisation.py
Analyse descriptive et visualisations - partie 2.c du guide de projet.

PRE-REQUIS : avoir execute 01_exploration_nettoyage.py au prealable
(genere data_clean/gares_frequentation.db).

pip install pandas matplotlib seaborn

SORTIES (dans data_clean/) :
    fig1_evolution_nationale.png
    fig2_top_regions_2024.png
    fig3_distribution_gares.png
    fig4_impact_covid.png
    fig5_top15_croissance.png
"""

import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os

sns.set_theme(style="whitegrid")
CLEAN_DIR = "data_clean"

conn = sqlite3.connect(os.path.join(CLEAN_DIR, "gares_frequentation.db"))
df = pd.read_sql_query("SELECT * FROM frequentation", conn)

# ----------------------------------------------------------------------
# 1. Statistiques descriptives globales (a inclure/commenter dans le rapport)
# ----------------------------------------------------------------------
print("=== Statistiques descriptives par annee ===")
print(df.groupby("annee")["voyageurs"].describe().round(0))

print("\n=== Part de valeurs manquantes par annee ===")
print(df.groupby("annee")["voyageurs_manquant"].mean().round(3))

# ----------------------------------------------------------------------
# 2. Evolution nationale 2015-2024
# ----------------------------------------------------------------------
evol = df.groupby("annee")["voyageurs"].sum().reset_index()
plt.figure(figsize=(10, 5))
sns.lineplot(data=evol, x="annee", y="voyageurs", marker="o", linewidth=2.5)
plt.title("Frequentation totale des gares SNCF, France entiere (2015-2024)")
plt.ylabel("Voyageurs (cumul national)")
plt.xlabel("Annee")
plt.tight_layout()
plt.savefig(os.path.join(CLEAN_DIR, "fig1_evolution_nationale.png"), dpi=150)
plt.close()

# ----------------------------------------------------------------------
# 3. Top 10 regions par frequentation 2024
# ----------------------------------------------------------------------
top_regions = (
    df[df["annee"] == 2024]
    .groupby("region")["voyageurs"].sum()
    .sort_values(ascending=False).head(10)
)
plt.figure(figsize=(10, 6))
sns.barplot(x=top_regions.values, y=top_regions.index, palette="Blues_r")
plt.title("Top 10 regions par frequentation des gares en 2024")
plt.xlabel("Voyageurs (2024)")
plt.tight_layout()
plt.savefig(os.path.join(CLEAN_DIR, "fig2_top_regions_2024.png"), dpi=150)
plt.close()

# ----------------------------------------------------------------------
# 4. Distribution de la frequentation par gare (2024, echelle log)
# ----------------------------------------------------------------------
data_2024 = df[(df["annee"] == 2024) & (df["voyageurs"] > 0)]["voyageurs"]
plt.figure(figsize=(8, 5))
sns.boxplot(y=data_2024)
plt.yscale("log")
plt.title("Distribution de la frequentation par gare en 2024 (echelle log)")
plt.ylabel("Voyageurs (log)")
plt.tight_layout()
plt.savefig(os.path.join(CLEAN_DIR, "fig3_distribution_gares.png"), dpi=150)
plt.close()

# ----------------------------------------------------------------------
# 5. Impact de la crise sanitaire (2019-2021)
# ----------------------------------------------------------------------
covid = df[df["annee"].isin([2019, 2020, 2021])].groupby("annee")["voyageurs"].sum()
plt.figure(figsize=(7, 5))
sns.barplot(x=covid.index.astype(str), y=covid.values, palette="Reds_r")
plt.title("Impact de la crise sanitaire sur la frequentation (2019-2021)")
plt.ylabel("Voyageurs")
plt.xlabel("Annee")
plt.tight_layout()
plt.savefig(os.path.join(CLEAN_DIR, "fig4_impact_covid.png"), dpi=150)
plt.close()

# ----------------------------------------------------------------------
# 6. Top 15 gares - plus forte croissance 2019 -> 2024
# ----------------------------------------------------------------------
piv = df[df["annee"].isin([2019, 2024])].pivot_table(
    index="nom_gare", columns="annee", values="voyageurs", aggfunc="sum"
).dropna()
piv = piv[piv[2019] > 50000]
piv["croissance_pct"] = 100 * (piv[2024] - piv[2019]) / piv[2019]
top15 = piv.sort_values("croissance_pct", ascending=False).head(15)

plt.figure(figsize=(10, 7))
sns.barplot(x=top15["croissance_pct"], y=top15.index, palette="Greens_r")
plt.title("Top 15 des gares - plus forte croissance de frequentation (2019-2024)")
plt.xlabel("Croissance (%)")
plt.tight_layout()
plt.savefig(os.path.join(CLEAN_DIR, "fig5_top15_croissance.png"), dpi=150)
plt.close()

print("\nGraphiques exportes dans data_clean/ (fig1 a fig5, .png, 150 dpi) - pretes pour le rapport et les annexes.")
conn.close()
