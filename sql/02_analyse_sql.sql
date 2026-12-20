-- 02_analyse_sql.sql
-- Requetes SQL : jointures, filtrage, agregation (partie 2.b du guide de projet)
-- A executer sur data_clean/gares_frequentation.db, par exemple :
--   sqlite3 data_clean/gares_frequentation.db
--   .read 02_analyse_sql.sql
-- ou bien depuis Python avec pandas.read_sql_query(requete, conn)

-- ============================================================
-- 1. JOINTURE : verifier l'association frequentation <-> referentiel
-- ============================================================
SELECT code_uic, annee, voyageurs, nom_gare, region
FROM frequentation
LIMIT 20;

-- ============================================================
-- 2. FILTRAGE : grandes gares (plus d'1 million de voyageurs en 2024)
-- ============================================================
SELECT nom_gare, region, voyageurs
FROM frequentation
WHERE annee = 2024 AND voyageurs > 1000000
ORDER BY voyageurs DESC;

-- ============================================================
-- 3. AGREGATION : frequentation totale par region et par annee
-- ============================================================
SELECT region, annee,
       SUM(voyageurs) AS total_voyageurs,
       COUNT(DISTINCT nom_gare) AS nb_gares
FROM frequentation
WHERE voyageurs IS NOT NULL AND region IS NOT NULL
GROUP BY region, annee
ORDER BY annee, total_voyageurs DESC;

-- ============================================================
-- 4. EVOLUTION NATIONALE 2015-2024
-- ============================================================
SELECT annee, SUM(voyageurs) AS total_national
FROM frequentation
WHERE voyageurs IS NOT NULL
GROUP BY annee
ORDER BY annee;

-- ============================================================
-- 5. TOP 15 des gares avec la plus forte croissance 2019 -> 2024
--    (2019 = derniere annee pleine avant la crise sanitaire)
-- ============================================================
WITH v2019 AS (
    SELECT code_uic, nom_gare, voyageurs AS voy_2019
    FROM frequentation WHERE annee = 2019
),
v2024 AS (
    SELECT code_uic, voyageurs AS voy_2024
    FROM frequentation WHERE annee = 2024
)
SELECT v2019.nom_gare,
       v2019.voy_2019,
       v2024.voy_2024,
       ROUND(100.0 * (v2024.voy_2024 - v2019.voy_2019) / NULLIF(v2019.voy_2019, 0), 1) AS croissance_pct
FROM v2019
JOIN v2024 ON v2019.code_uic = v2024.code_uic
WHERE v2019.voy_2019 > 50000
ORDER BY croissance_pct DESC
LIMIT 15;

-- ============================================================
-- 6. IMPACT COVID : variation 2019 -> 2020 par region
-- ============================================================
SELECT region,
       SUM(CASE WHEN annee = 2019 THEN voyageurs ELSE 0 END) AS total_2019,
       SUM(CASE WHEN annee = 2020 THEN voyageurs ELSE 0 END) AS total_2020,
       ROUND(100.0 * (SUM(CASE WHEN annee = 2020 THEN voyageurs ELSE 0 END)
             - SUM(CASE WHEN annee = 2019 THEN voyageurs ELSE 0 END))
             / NULLIF(SUM(CASE WHEN annee = 2019 THEN voyageurs ELSE 0 END), 0), 1) AS variation_pct
FROM frequentation
WHERE annee IN (2019, 2020) AND region IS NOT NULL
GROUP BY region
ORDER BY variation_pct ASC;

-- ============================================================
-- 7. GARES EN DECLIN STRUCTUREL (2015 -> 2024, hors effet COVID ponctuel)
-- ============================================================
SELECT nom_gare, region,
       MAX(CASE WHEN annee = 2015 THEN voyageurs END) AS voy_2015,
       MAX(CASE WHEN annee = 2024 THEN voyageurs END) AS voy_2024
FROM frequentation
GROUP BY code_uic, nom_gare, region
HAVING voy_2015 IS NOT NULL AND voy_2024 IS NOT NULL AND voy_2015 > voy_2024
ORDER BY (voy_2015 - voy_2024) DESC
LIMIT 15;
