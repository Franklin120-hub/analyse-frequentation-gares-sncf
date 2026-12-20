"""
01_exploration_nettoyage.py
Pipeline de chargement, exploration et nettoyage des données de frequentation
des gares SNCF (2015-2024).

Projet Bachelor 2 - Data & Business Intelligence
Cabinet fictif "Railia Conseil"

PRE-REQUIS (a faire AVANT de lancer ce script) :
    1. Telecharger les deux fichiers CSV :
       - frequentation-gares.csv
         -> https://ressources.data.sncf.com/explore/dataset/frequentation-gares/
            (bouton "Export" en haut a droite -> format CSV)
       - gares-de-voyageurs.csv
         -> https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/
            (bouton "Export" -> format CSV)
    2. Les placer dans un sous-dossier "data_raw/" a cote de ce script.
    3. pip install pandas numpy

SORTIES (dans data_clean/) :
    - gares_frequentation_clean.csv   table nettoyee, format long, avec region
    - gares_frequentation.db          base SQLite nettoyee
    - dump_gares_frequentation.sql    export SQL pour le ZIP de rendu
"""

import pandas as pd
import numpy as np
import sqlite3
import re
import os

from departements_regions import code_commune_to_region

RAW_DIR = "data_raw"
CLEAN_DIR = "data_clean"
os.makedirs(CLEAN_DIR, exist_ok=True)

# ----------------------------------------------------------------------
# 1. CHARGEMENT
# ----------------------------------------------------------------------
# Les exports Opendatasoft (SNCF) utilisent en general le point-virgule comme
# separateur. On teste plusieurs separateurs pour s'adapter automatiquement.

def load_csv_smart(path):
    for sep in [";", ",", "\t"]:
        try:
            df = pd.read_csv(path, sep=sep, encoding="utf-8")
            if df.shape[1] > 1:
                return df, sep
        except Exception:
            continue
    raise ValueError(f"Impossible de lire {path} avec les separateurs testes.")

freq_path = os.path.join(RAW_DIR, "frequentation-gares.csv")
gares_path = os.path.join(RAW_DIR, "gares-de-voyageurs.csv")

df_freq, sep_freq = load_csv_smart(freq_path)
df_gares, sep_gares = load_csv_smart(gares_path)

print(f"[frequentation-gares] separateur detecte : '{sep_freq}' | shape = {df_freq.shape}")
print(f"[gares-de-voyageurs]  separateur detecte : '{sep_gares}' | shape = {df_gares.shape}")

# ----------------------------------------------------------------------
# 2. EXPLORATION INITIALE
# A documenter dans le rapport (partie 2.b) : nombre de lignes/colonnes,
# types, volumetrie des valeurs manquantes.
# ----------------------------------------------------------------------
print("\n--- Colonnes frequentation-gares ---")
print(df_freq.columns.tolist())
print("\n--- Types & valeurs manquantes (frequentation-gares) ---")
print(df_freq.dtypes)
print(df_freq.isna().sum().sort_values(ascending=False).head(20))

print("\n--- Colonnes gares-de-voyageurs ---")
print(df_gares.columns.tolist())

# ----------------------------------------------------------------------
# 3. PASSAGE EN FORMAT LONG (une ligne = une gare x une annee)
# ----------------------------------------------------------------------
# Le fichier frequentation-gares est au format "large" : une colonne
# "Total Voyageurs <ANNEE>" par annee, de 2015 a 2024. On detecte ces
# colonnes par regex pour ne pas dependre du nommage exact, qui peut
# legerement varier selon le millesime du fichier telecharge.

year_cols_voy = [c for c in df_freq.columns
                  if re.search(r"20\d{2}", c) and "voyageur" in c.lower() and "non" not in c.lower()]

id_cols = [c for c in df_freq.columns if c not in year_cols_voy]

print("\nColonnes identifiantes conservees :", id_cols)
print("Colonnes annuelles 'voyageurs' detectees :", year_cols_voy)

if not year_cols_voy:
    raise ValueError(
        "Aucune colonne annuelle detectee automatiquement. "
        "Affichez df_freq.columns.tolist() et ajustez la regex de detection ci-dessus."
    )

df_long = df_freq.melt(id_vars=id_cols, value_vars=year_cols_voy,
                        var_name="annee_brut", value_name="voyageurs")
df_long["annee"] = df_long["annee_brut"].str.extract(r"(20\d{2})").astype("Int64")
df_long = df_long.drop(columns="annee_brut")

# ----------------------------------------------------------------------
# 4. NETTOYAGE
# ----------------------------------------------------------------------
n_avant = len(df_long)

# 4.1 Doublons
n_doublons = df_long.duplicated().sum()
df_long = df_long.drop_duplicates()

# 4.2 Standardisation du code UIC (identifiant gare, sur 8 chiffres)
uic_col_freq = next((c for c in id_cols if "uic" in c.lower()), None)
if uic_col_freq:
    df_long[uic_col_freq] = (
        df_long[uic_col_freq].astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.extract(r"(\d+)")[0]
        .str.zfill(8)
    )

# 4.3 Valeurs manquantes / aberrantes sur "voyageurs"
n_na_voyageurs = df_long["voyageurs"].isna().sum()
n_negatifs = (df_long["voyageurs"] < 0).sum()

# On NE supprime PAS les lignes manquantes (elles renseignent sur la
# disponibilite reelle de la donnee par gare/annee, info utile pour
# discuter les limites de l'analyse). On les flague, et on neutralise
# les valeurs negatives aberrantes.
df_long["voyageurs"] = df_long["voyageurs"].apply(lambda x: np.nan if pd.notna(x) and x < 0 else x)
df_long["voyageurs_manquant"] = df_long["voyageurs"].isna()

# 4.4 Uniformisation des noms de colonnes (snake_case)
def to_snake(col):
    col = col.strip().lower()
    col = re.sub(r"[^a-z0-9]+", "_", col)
    return col.strip("_")

df_long.columns = [to_snake(c) for c in df_long.columns]
df_gares.columns = [to_snake(c) for c in df_gares.columns]

print(f"\nNettoyage : {n_doublons} doublons supprimes sur {n_avant} lignes")
print(f"Valeurs manquantes sur 'voyageurs' : {n_na_voyageurs} ({n_na_voyageurs/n_avant:.1%})")
print(f"Valeurs negatives corrigees (mises a NaN) : {n_negatifs}")

# ----------------------------------------------------------------------
# 5. JOINTURE avec le referentiel des gares (region, commune, geoloc)
# ----------------------------------------------------------------------
uic_join_freq = next((c for c in df_long.columns if "uic" in c), None)
uic_join_gares = next((c for c in df_gares.columns if "uic" in c), None)

if uic_join_gares:
    df_gares[uic_join_gares] = (
        df_gares[uic_join_gares].astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.extract(r"(\d+)")[0]
        .str.zfill(8)
    )

df_final = df_long.merge(
    df_gares, left_on=uic_join_freq, right_on=uic_join_gares,
    how="left", suffixes=("", "_ref")
)

taux_jointure = df_final[uic_join_gares].notna().mean() if uic_join_gares else None
print(f"\nTaux de jointure reussie avec le referentiel des gares : {taux_jointure:.1%}" if taux_jointure else "")

# ----------------------------------------------------------------------
# 6. RATTACHEMENT REGION (a partir du code commune INSEE)
# ----------------------------------------------------------------------
commune_col = next((c for c in df_final.columns if "code_commune" in c), None)
if commune_col:
    df_final["region"] = df_final[commune_col].apply(code_commune_to_region)
    print(f"Gares sans region identifiee : {df_final['region'].isna().sum()}")
else:
    print("ATTENTION : colonne code_commune introuvable, region non calculee. "
          "Verifiez df_gares.columns.tolist() et adaptez 'commune_col'.")

# ----------------------------------------------------------------------
# 7. EXPORT
# ----------------------------------------------------------------------
csv_out = os.path.join(CLEAN_DIR, "gares_frequentation_clean.csv")
df_final.to_csv(csv_out, index=False)
print(f"\nFichier nettoye exporte : {csv_out} ({df_final.shape[0]} lignes, {df_final.shape[1]} colonnes)")

db_path = os.path.join(CLEAN_DIR, "gares_frequentation.db")
conn = sqlite3.connect(db_path)
df_final.to_sql("frequentation", conn, if_exists="replace", index=False)
df_gares.to_sql("referentiel_gares", conn, if_exists="replace", index=False)
conn.commit()

# Export du dump SQL demande dans le ZIP de rendu (base de donnees nettoyee)
dump_path = os.path.join(CLEAN_DIR, "dump_gares_frequentation.sql")
with open(dump_path, "w", encoding="utf-8") as f:
    for line in conn.iterdump():
        f.write(f"{line}\n")
conn.close()

print(f"Base SQLite exportee : {db_path}")
print(f"Dump SQL exporte (a inclure dans le ZIP) : {dump_path}")
