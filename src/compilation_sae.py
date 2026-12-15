import pandas as pd
from pathlib import Path
import os
from dotenv import load_dotenv

colonnes_utiles_mco = ["FI", "LIT_MED","JLI_MED","JOU_MED","SEJHC_MED"]
colonnes_utiles_mcoped = ["FI", "LIT_MED_PED","JOU_MED_PED","SEJHC_MED_PED"]
colonnes_utiles_urgences2 = ["FI","DTHOSP", "URG", "PASSU"]


def compilation_sae(annee) :
    dossier = f"data/raw/sae/{annee}"

    #On met au même format les colonnes FI pour tous les fichiers (parfois FI, parfois fi)
    def lire(t) : 
        if annee in [2024, 2025] : 
            df = pd.read_parquet(f"{dossier}/{t}_{annee}r.parquet")     
        else : 
            df = pd.read_csv(f"{dossier}/{t}_{annee}r.csv", sep = ";", dtype={"FI":str, "DEP":str}, encoding="latin-1")

        df.columns = df.columns.str.strip().str.upper()

        return df

    #Force le type str pour FI et DEP dans les fichiers parquets
    df_id = lire("id")
    df_id["FI"] = df_id["FI"].astype(str)
    df_id.loc[df_id["DEP"].notna(),"DEP"] = df_id["DEP"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(2) # si DEP est manquant, l'info reste vide
    df_mco = lire("mco")[colonnes_utiles_mco].copy()
    df_mco["FI"] = df_mco["FI"].astype(str)
    df_mcoped = lire("mcoped")[colonnes_utiles_mcoped].copy()
    df_mcoped["FI"] = df_mcoped["FI"].astype(str)

    #On pivot le fichier sinon car code FI qui est séparé en 2 lignes (général et pédiatrique). On passe en colonne.
    df_urgence = lire("urgences2")[colonnes_utiles_urgences2].copy()
    urg_pivot = df_urgence.pivot_table(index = "FI", columns = "URG", values = ["PASSU", "DTHOSP"], aggfunc = "sum", fill_value = 0,)
    urg_pivot.columns = [f"{val}_{urg}" for val,urg in urg_pivot.columns]
    urg_pivot = urg_pivot.reset_index()
    urg_pivot["FI"] = urg_pivot["FI"].astype(str)

    sae = df_id.merge(df_mco, how='left', on="FI", validate = "one_to_one")
    sae = sae.merge(df_mcoped, how='left', on="FI", validate = "one_to_one")
    sae = sae.merge(urg_pivot, how='left', on="FI", validate = "one_to_one")
    print(f"Annee {annee} -> Longueur initiale vs longueur finale après merge : {len(df_id)} == {len(sae)}")
    sae["annee"] = annee
    
    return sae

sae = pd.concat([compilation_sae(a) for a in [2022,2023,2024,2025]], ignore_index = True)

colonnes_utiles_sae = ["FI","DEP", "REG", "annee", "LIT_MED","JLI_MED","JOU_MED","SEJHC_MED","LIT_MED_PED","JOU_MED_PED","SEJHC_MED_PED" ,"DTHOSP_GEN", "DTHOSP_PED", "PASSU_GEN", "PASSU_PED"]
sae_finale = sae[colonnes_utiles_sae].copy()

dossier = "data/processed/sae/compile"
fichier = "sae_finale.csv"

Path(dossier).mkdir(parents=True, exist_ok=True)
chemin_complet = os.path.join(dossier, fichier)
sae_finale.to_csv(chemin_complet, index=False)

#Vérification si les LIT_MED_PED sont inclus dans LIT_MED     
print((sae_finale.loc[sae_finale["LIT_MED"] == 0, "LIT_MED_PED"]>0).sum())
print((sae_finale["LIT_MED_PED"] > sae_finale["LIT_MED"]).sum())

print(sorted(sae_finale["DEP"].dropna().unique()))