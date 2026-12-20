"""Cellule de vérification — à lancer depuis la racine du projet après le script 01.
Les chemins/colonnes correspondent à 01_exploration_nettoyage.py et à sa base SQLite.
Les CSV bruts sont requis pour les dimensions, doublons et valeurs négatives avant correction.
"""
from pathlib import Path
import re
import sqlite3
import pandas as pd

RAW = Path("data_raw")
CLEAN = Path("data_clean")
FREQ_CSV = RAW / "frequentation-gares.csv"
GARES_CSV = RAW / "gares-de-voyageurs.csv"
DB = CLEAN / "gares_frequentation.db"


def lire_csv(path):
    for sep in (";", ",", "\t"):
        try:
            df = pd.read_csv(path, sep=sep, encoding="utf-8")
            if df.shape[1] > 1:
                return df
        except Exception:
            pass
    raise ValueError(f"Impossible de lire le CSV avec les séparateurs attendus : {path}")


def fmt(x):
    return f"{x:,}".replace(",", " ")


def main():
    if not DB.exists():
        raise FileNotFoundError(f"{DB} introuvable : exécuter d'abord 01_exploration_nettoyage.py.")
    with sqlite3.connect(DB) as conn:
        df = pd.read_sql_query("SELECT * FROM frequentation", conn)

    required = {"annee", "voyageurs", "voyageurs_manquant", "region", "nom_gare"}
    absent = sorted(required - set(df.columns))
    if absent:
        raise ValueError(f"Colonnes manquantes dans frequentation : {absent}")
    uic_cols = [c for c in df.columns if "uic" in c.lower()]
    if not uic_cols:
        raise ValueError("Aucune colonne UIC repérée dans la table frequentation.")
    uic = uic_cols[0]

    print("=== CONTRÔLES DES CSV BRUTS (avant nettoyage) ===")
    raw_ok = FREQ_CSV.exists() and GARES_CSV.exists()
    if raw_ok:
        raw_freq, raw_gares = lire_csv(FREQ_CSV), lire_csv(GARES_CSV)
        year_cols = [c for c in raw_freq.columns if re.search(r"20\d{2}", c) and "voyageur" in c.lower() and "non" not in c.lower()]
        if not year_cols:
            raise ValueError("Aucune colonne annuelle voyageurs détectée selon la règle du script 01.")
        id_cols = [c for c in raw_freq.columns if c not in year_cols]
        long = raw_freq.melt(id_vars=id_cols, value_vars=year_cols, var_name="annee_brut", value_name="voyageurs")
        before = len(long)
        duplicates = int(long.duplicated().sum())
        v = pd.to_numeric(long["voyageurs"], errors="coerce")
        negatives = int(v.lt(0).sum())
        missing_raw = int(v.isna().sum())
        print(f"Dimensions brutes frequentation-gares.csv : {raw_freq.shape[0]} lignes × {raw_freq.shape[1]} colonnes")
        print(f"Dimensions brutes gares-de-voyageurs.csv : {raw_gares.shape[0]} lignes × {raw_gares.shape[1]} colonnes")
        print(f"Lignes gare×année avant déduplication (format long) : {fmt(before)}")
        print(f"Doublons stricts supprimés par 01 : {fmt(duplicates)}")
        print(f"Valeurs négatives avant neutralisation par 01 : {fmt(negatives)}")
        print(f"Valeurs voyageurs manquantes avant jointure : {fmt(missing_raw)}")
    else:
        print(f"CSV indisponibles ({FREQ_CSV} et/ou {GARES_CSV}) : dimensions brutes, doublons et négatifs non calculés.")

    print("\n=== CONTRÔLES DE LA BASE SQLITE (data_clean/gares_frequentation.db) ===")
    missing_flag = df["voyageurs_manquant"].fillna(False).astype(bool)
    n_missing = int(missing_flag.sum())
    print(f"Lignes après nettoyage/jointure : {fmt(len(df))}")
    print(f"Valeurs manquantes signalées (voyageurs_manquant=True) : {fmt(n_missing)} ({n_missing / len(df):.1%} si lignes présentes)")
    print(f"Drapeau voyageurs_manquant présent : {'OUI' if 'voyageurs_manquant' in df.columns else 'NON'}")
    print(f"Valeurs négatives encore présentes après nettoyage : {fmt(int(pd.to_numeric(df['voyageurs'], errors='coerce').lt(0).sum()))}")
    print(f"Stations distinctes (code UIC {uic}) : {fmt(df[uic].nunique(dropna=True))}")
    region_rate = df["region"].notna().mean() if len(df) else float("nan")
    print(f"Taux de rattachement à une région (region non nulle / lignes) : {region_rate:.1%}")

    # Une station est évaluée par code UIC, contrairement au notebook qui pivote par nom_gare.
    vals = df[df["annee"].isin([2019, 2024]) & df[uic].notna() & df["voyageurs"].notna()]
    piv = vals.pivot_table(index=uic, columns="annee", values="voyageurs", aggfunc="sum").dropna(subset=[2019, 2024])
    piv = piv[piv[2019] > 0].copy()
    piv["variation_pct"] = 100 * (piv[2024] - piv[2019]) / piv[2019]
    decline = piv[piv["variation_pct"] < 0].sort_values("variation_pct")
    growth = piv[piv["variation_pct"] > 0].sort_values("variation_pct", ascending=False)
    names = df.dropna(subset=[uic]).drop_duplicates(uic).set_index(uic)["nom_gare"]
    print(f"Stations en déclin 2019–2024 (UIC, données présentes aux deux dates) : {fmt(len(decline))}")
    print("Top 10 déclins (UIC, variation %, valeurs 2019 → 2024) :")
    for code, row in decline.head(10).iterrows():
        print(f"  {names.get(code, '(nom indisponible)')} | UIC {code} | {row['variation_pct']:.1f}% | {fmt(int(row[2019]))} → {fmt(int(row[2024]))}")

    reg24 = df[(df["annee"] == 2024) & df["voyageurs"].notna() & df["region"].notna()].groupby("region")["voyageurs"].sum().sort_values(ascending=False)
    print("Top 5 régions par total voyageurs en 2024 :")
    for i, (region, total) in enumerate(reg24.head(5).items(), 1):
        print(f"  {i}. {region} : {fmt(int(total))}")

    print("Top 10 croissance 2019–2024 (UIC, parmi les stations >50 000 voyageurs en 2019) :")
    top_growth = growth[piv.loc[growth.index, 2019] > 50_000].head(10)
    for i, (code, row) in enumerate(top_growth.iterrows(), 1):
        print(f"  {i}. {names.get(code, '(nom indisponible)')} | UIC {code} | +{row['variation_pct']:.1f}% | {fmt(int(row[2019]))} → {fmt(int(row[2024]))}")

    print("Candidats de priorité (pré-classement à vérifier; critère = plus forte croissance %, seuil 2019 >50 000) :")
    for i, (code, row) in enumerate(top_growth.head(5).iterrows(), 1):
        print(f"  {i}. {names.get(code, '(nom indisponible)')} | UIC {code} | +{row['variation_pct']:.1f}%")

    print("ATTENTION NOTEBOOK vs SQL : le notebook 04 regroupe par nom_gare, alors que cette vérification regroupe par code UIC.")
    print("Des gares distinctes peuvent partager un nom et un UIC peut être représenté par plusieurs libellés; comparer les classements avec prudence.")
    print("Le taux region non nulle mesure le rattachement territorial, pas la qualité ni le taux de succès de la jointure au référentiel.")


if __name__ == "__main__":
    main()
