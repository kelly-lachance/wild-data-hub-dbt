import logging
from google.cloud import bigquery
from google.api_core.exceptions import NotFound
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timezone
import hashlib
import json
import glob
import pandas as pd


load_dotenv()

client = bigquery.Client()
TABLE_ID = "vigie-hiver.raw_odisse.raw_sae"
COLONNES_KEY_SAE = ["FI" , "annee"]

Path("logs/").mkdir(parents=True, exist_ok=True)

logging.basicConfig(
     filename="logs/pipeline.log",
     level=logging.INFO,
     format="%(asctime)s %(levelname)-8s %(message)s",
     encoding="utf-8",
)

def get_existing_hashes(table_id: str) -> set:
    """Récupère l'ensemble des row_hash déjà présents dans la table."""
    try: 
        query = f"SELECT DISTINCT row_hash_contenu FROM `{table_id}`"
        return {row.row_hash_contenu for row in client.query(query).result()}
    except NotFound:                                                    #si la table n'existe pas
        return set()
    

def calculer_hash_cle(row: dict, cols_to_hash: list) -> str:
    """Appliquer le hash uniquement sur les colonnes voulues (colonnes clés)"""
    filtered_row = {k: row[k]for k in cols_to_hash}
    row_str = json.dumps(filtered_row, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(row_str.encode()).hexdigest()


def calculer_hash_contenu(row: dict) -> str:
    """Appliquer le hash sur toutes les colonnes"""
    row_str = json.dumps(row, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(row_str.encode()).hexdigest()


def enrichir_lignes(data: list) -> list:
    """ Crée un colonne inserted_at sur la base du hash_contenu"""
    now = datetime.now(timezone.utc).isoformat()
    enriched= []
    for row in data:
        row_copy = dict(row)
        row_copy["row_hash_cle"] = calculer_hash_cle(row, COLONNES_KEY_SAE)
        row_copy["row_hash_contenu"] = calculer_hash_contenu(row)
        row_copy["inserted_at"] = now
        enriched.append(row_copy)
    return enriched


def charger_bigquery():
    liste_incr = sorted(glob.glob("data/processed/sae/compile/sae_finale_2022_*.csv"))
    if not liste_incr: 
        message = f"Fichiers absents : {liste_incr}"
        logging.error(message)
        raise ValueError(message) 
    mon_fichier_sae = liste_incr[-1]  #on prend la dernière version à jour du fichier compilé sae
    df_sae = pd.read_csv(mon_fichier_sae, dtype={"DEP": str, "FI": str})
    df_sae = df_sae.astype(object).where(df_sae.notna(), None) # Remplace les valeurs NaN de pandas (non lues en json) en None

    existing = get_existing_hashes(TABLE_ID)
    nouvelles = [row for row in enrichir_lignes(df_sae.to_dict("records")) if row["row_hash_contenu"] not in existing]

    if not nouvelles:
        logging.info("Aucune nouvelle ligne issue de la base compilé sae : tout est déjà en base BQ")
        return
        
    #Configuration du chargement
    job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_APPEND",  # ajoute les lignes sans vider la table
            autodetect=True,                   # BigQuery détecte les types automatiquement
        )

    #Envoi dans BigQuery
    load_job = client.load_table_from_json(nouvelles, TABLE_ID, job_config = job_config)
    load_job.result() # attend la fin du job avant de continuer

    logging.info(f"Succès : {len(nouvelles)} lignes sae insérées dans BQ.")



if __name__ == "__main__":
    charger_bigquery()        
