WITH source AS (
    SELECT * FROM {{source('brut', 'raw_ira')}}
),

dedoublonne AS (
    SELECT * FROM source
    QUALIFY ROW_NUMBER() OVER (PARTITION BY row_hash_cle ORDER BY inserted_at DESC) = 1
)

SELECT
    inserted_at, 
    row_hash_cle, 
    SAFE_CAST(tmp AS INT64) AS annee,
    SAFE_CAST(valeur AS INT64) AS valeur,
    date_lib,
    row_hash_contenu, 
    categorie, 
    indicateur,
    SAFE_CAST(dep AS STRING) AS dep,
    LPAD(SAFE_CAST(reg AS STRING),2,'0') AS reg,
    unite
FROM dedoublonne
WHERE 
    dep NOT IN ("971", "972", "973", "974", "975", "976", "999")
    AND SAFE_CAST(tmp AS INT64) NOT IN (2020, 2021)
    AND categorie IN ("00-14 ans", "15-64 ans", "65 ans ou plus")

