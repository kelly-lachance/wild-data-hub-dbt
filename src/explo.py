import pandas as pd
import os


#URL_IRA = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/ma-region-epidemies-hivernales-ira/exports/csv"
#FICHIER_IRA = "data/odisse/ira.parquet"

#if not os.path.exists(FICHIER_IRA):
#   os.makedirs("data", exist_ok=True)
#    df = pd.read_csv(URL_IRA, sep=";", dtype={"dep": str, "reg": str})
#    df.to_parquet(FICHIER_IRA, index=False)

#df = pd.read_parquet(FICHIER_IRA)


#print(df.info())

#print(df.info())
#departements = sorted(df["dep"].unique())
#print(departements)
#print(len(departements))
#print(df.loc[df["dep"] == "999" , ["reg", "dep"]])
#regions = sorted(df["reg"].unique())
#print(regions)

#print(df.groupby(["tmp", "dep","categorie"])["date_lib"].count())

#df["semaine"] = df["date_lib"].str.split("-").str[1]
#df["annee"] = df["date_lib"].str.split("-").str[0]
#print(df.head())
#print(df.groupby(["dep"])["date_lib"].nunique().describe())
#DEP_EXCLUS = ["971", "972", "973", "974", "975", "976", "999"]
#ANNEE_EXCLUES = ["2020", "2021"]
#df = df[~df["dep"].isin(DEP_EXCLUS)]
#df = df[~df["annee"].isin(ANNEE_EXCLUES)]

#n = df.groupby("dep")["date_lib"].nunique()
#print(n[n < n.max()])

#print(df["indicateur"].value_counts())

#print(df.groupby("indicateur")["unite"].describe())
#print(df[df["indicateur"] == "Hospitalisation après passages aux urgences"].describe())
#print(df[(df["valeur"] == 100000) & (df["dep"] == "55")].groupby(["indicateur", "categorie", "date_lib"]).size())

#tous = set(df["dep"].unique())

#sos = set(df.loc[df["indicateur"] =="Actes SOS médecins", "dep"].unique())

#sans_sos = sorted(tous - sos)

#print(sans_sos, len(sans_sos))

#extremes = df[df["valeur"] >= 50000]
#print(len(extremes))
#print(extremes.groupby(["indicateur", "categorie"]).size())

#toutes = set(df["date_lib"].unique())
#manque = sorted(toutes - set(df.loc[df["dep"] == "53", "date_lib"]))
#print(manque)
#print(df.loc[df["dep"] == "972", ["dep", "reg"]].drop_duplicates())



#df["cle"] = df["dep"] + "_" + df["date_lib"] + "_" + df["categorie"] + "_" + df["indicateur"]
#print(df["cle"].is_unique)
#print(df[df["cle"].duplicated()])

#print(df["categorie"].value_counts())
#print(df.loc[df["categorie"] == "Tous âges" , "dep"])

df_urgence= pd.read_parquet(f"data/raw/sae/2025/urgences2_2025r.parquet")
print(df_urgence["URG"].value_counts())