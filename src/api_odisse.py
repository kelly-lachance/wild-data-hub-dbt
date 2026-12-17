import requests
import time
import logging
from google.cloud import bigquery
from google.api_core.exceptions import NotFound
from pathlib import Path
from dotenv import load_dotenv
import os
from datetime import datetime, timezone, date
import hashlib
import json


load_dotenv()

client = bigquery.Client()
TABLE_ID = "vigie-hiver.raw_odisse.raw_ira"
COLONNES_KEY_ODISSE = ["dep" , "date_lib" , "categorie", "indicateur"]

Path("data/raw/odisse").mkdir(parents=True, exist_ok=True)
Path("logs/").mkdir(parents=True, exist_ok=True)

logging.basicConfig(
     filename="logs/pipeline.log",
     level=logging.INFO,
     format="%(asctime)s %(levelname)-8s %(message)s",
     encoding="utf-8",
)

ENTETES = {"User-Agent": "bootcamp-data/1.0 (+https://github.com/kelly-lachance)"}

def appeler_api(url, parametres) : 
    """Appelle l'API avec 3 tentatives, renvoie la réponse ou lève une erreur."""
    for tentative in range(3) : 
        try : 
            r = requests.get(url, headers=ENTETES, timeout=60, params=parametres)
            r.raise_for_status()  
            return r
        except requests.exceptions.Timeout : 
            logging.warning(f"{url} __ {parametres} --> Tentative {tentative +1} échouée. Attendre 15s avant nouvelle tentative")
            time.sleep(15)
        except requests.exceptions.HTTPError as e :
            if e.response.status_code >= 500 : 
                logging.warning(f"{url} __ {parametres} --> le serveur a répondu par une erreur : {e}. Tentative {tentative +1} échouée. Attendre 15s avant nouvelle tentative")
                time.sleep(15)
            else : 
                logging.error(f"{url} __ {parametres} --> le serveur a répondu par une erreur {e}. Inutile de ressayer, il faut corriger")
                raise
        except requests.exceptions.RequestException as e :
            logging.warning(f"{url} __ {parametres} --> Problème réseau : {e}. Tentative {tentative +1} échouée. Attendre 15s avant nouvelle tentative")
            time.sleep(15)
    message = f"{url} __ {parametres} --> Nombre de tentative réalisée : {tentative +1}. Recommencer demain"
    logging.error(message)
    raise RuntimeError (message)


def get_date_debut_incr(table_id: str):
    "Récupère la dernière date chargée dans BigQuery, avec un interval de 4 semaines avant pour récupérer les potentielles révision de données dans l'API"
    try : 
        query = f"SELECT DATE_SUB(MAX(CAST(date AS DATE)), INTERVAL 4 WEEK) AS last_date FROM `{table_id}`"
        results = client.query(query).result()
        for row in results: 
            return row.last_date 
    except NotFound:
        pass
    return None


def get_existing_hashes(table_id: str) -> set:
    """Récupère l'ensemble des row_hash déjà présents dans la table."""
    try: 
        query = f"SELECT DISTINCT row_hash_contenu FROM `{table_id}`"
        return {row.row_hash_contenu for row in client.query(query).result()}
    except NotFound:                                                    #si la table n'existe pas
        return set()


def calculer_hash_cle(row: dict, cols_to_hash: list) -> str:
    """Appliquer le hash uniquement sur les colonnes voulues"""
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
        row_copy["row_hash_cle"] = calculer_hash_cle(row, COLONNES_KEY_ODISSE)
        row_copy["row_hash_contenu"] = calculer_hash_contenu(row)
        row_copy["inserted_at"] = now
        enriched.append(row_copy)
    return enriched


def charger_bigquery():
    URL = os.getenv("ODISSE_URL")
    if not URL : 
        message = "URL vide - chargement impossible"
        logging.error(message)
        raise ValueError (message)
    else :
        derniere_date = get_date_debut_incr(TABLE_ID)
        if not derniere_date: 
            r = appeler_api(URL, {})
        else : 
            r = appeler_api(URL, {"where": f"date >= '{derniere_date}'"})
        mon_fichier_odisse = f"data/raw/odisse/ira_incr_{date.today()}.json"
        with open(mon_fichier_odisse, "wb") as f:
                f.write(r.content)
                logging.info(f"Le chargement des données est OK. Fichier présent dans le chemin {f}") #chargement en local en //
        data = r.json()
        
        existing = get_existing_hashes(TABLE_ID)
        nouvelles = [row for row in enrichir_lignes(data) if row["row_hash_contenu"] not in existing]

        if not nouvelles:
            logging.info("Aucune nouvelle ligne issue de l'api_odisse : tout est déjà en base")
            return
        
        #Configuration du chargement
        job_config = bigquery.LoadJobConfig(
            write_disposition="WRITE_APPEND",  # ajoute les lignes sans vider la table
            autodetect=True,                   # BigQuery détecte les types automatiquement
        )

        #Envoi dans BigQuery
        load_job = client.load_table_from_json(nouvelles, TABLE_ID, job_config = job_config)
        load_job.result() # attend la fin du job avant de continuer

        logging.info(f"Succès : {len(nouvelles)} lignes odisse insérées.")



if __name__ == "__main__":
    charger_bigquery()

