import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy import text
from donnees.donnees_geo import LISTE_REGIONS, LISTE_DEPARTEMENTS

# Connexion à la BDD
engine = create_engine("mysql+pymysql://root:@localhost/bdd_sae")

# Lecture des différents fichiers de données
df_deparements_adjacents = pd.read_csv('donnees/departements_adjacent.csv', dtype=str)

xlsx = pd.ExcelFile("donnees/crimes.xlsx")
feuilles = xlsx.sheet_names

if "Présentation" in feuilles :
    feuilles.remove("Présentation")

print(feuilles)

# Préparation de la table régions
regions = pd.DataFrame(LISTE_REGIONS, columns=["code_region", "nom_region"])

# Préparation de la table départements
departements = pd.DataFrame(LISTE_DEPARTEMENTS, columns=["code_departement", "nom_departement","code_region"])

# Préparation de la table index_crimes
index_crimes = pd.read_excel(
    xlsx,
    sheet_name=feuilles[0],
    usecols="A:B",
    skiprows=2
)
index_crimes = index_crimes.rename(columns={'Code index':'code_index','Libellé index \ CSP':'libelle'})

# Préparation de la table annees
annees = []
for feuille in feuilles :
    annee = int(feuille[-4:])
    if annee not in annees :
        annees.append(annee)
annees = pd.DataFrame(annees, columns=["annee"])

# Préparation de la table des perimetres
listes_perimetres = []
for feuille in feuilles:
    if "PN" in feuille:
        df_temp = []
        df_feuille = pd.read_excel(xlsx, sheet_name=feuille, header=None)
        df_extracted = df_feuille.iloc[1:2, 2:]
        df_temp = df_extracted.transpose()
        df_temp.columns = ['libelle_perimetre']
        listes_perimetres.append(df_temp)

perimetres = pd.concat(listes_perimetres, ignore_index=True)
perimetres = perimetres.drop_duplicates(subset='libelle_perimetre', keep='first')
perimetres = perimetres.dropna()

# Préparation de la table unites
all_df = []
for feuille in feuilles :
    if "GN" in feuille :
        df_feuille = pd.read_excel(xlsx, sheet_name=feuille, header=None)
        df_extracted = df_feuille.iloc[0:2, 2:]
        df_temp = df_extracted.transpose()
        df_temp.columns = ['code_departement','nom_unite']
        df_temp['perimetre'] = None
        all_df.append(df_temp)
    
    if "PN" in feuille :
        df_feuille = pd.read_excel(xlsx, sheet_name=feuille, header=None)
        df_extracted = df_feuille.iloc[0:3, 2:]
        df_temp = df_extracted.transpose()
        df_temp.columns = ['code_departement','perimetre','nom_unite']
        all_df.append(df_temp)

df_final = pd.concat(all_df, ignore_index=True)
subset_colonnes = ['code_departement','nom_unite']
df_final = df_final.drop_duplicates(subset=subset_colonnes, keep='first')
df_final = df_final[['nom_unite', 'code_departement']]
unites = df_final.dropna(subset=['nom_unite'])

# Ecriture des données dans MySQL
with engine.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
    conn.execute(text("TRUNCATE TABLE index_crimes"))
    conn.execute(text("TRUNCATE TABLE departements"))
    conn.execute(text("TRUNCATE TABLE regions"))
    conn.execute(text("TRUNCATE TABLE unites"))
    conn.execute(text("TRUNCATE TABLE crimes"))
    conn.execute(text("TRUNCATE TABLE police"))
    conn.execute(text("TRUNCATE TABLE gendarmerie"))
    conn.execute(text("TRUNCATE TABLE perimetres"))
    conn.execute(text("TRUNCATE TABLE departements_adjacents"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

# Insertion des tables
print("Chargement de la table index_crimes vers MySQL...")
index_crimes.to_sql("index_crimes", con=engine, if_exists="append", index=False)
print("Chargement de la table regions vers MySQL...")
regions.to_sql("regions", con=engine, if_exists="append", index=False)
print("Chargement de la table departements vers MySQL...")
departements.to_sql("departements", con=engine, if_exists="append", index=False)
print("Chargement de la table perimetres vers MySQL...")
perimetres.to_sql("perimetres", con=engine, if_exists="append", index=False)
print("Chargement de la table annees vers MySQL...")
annees.to_sql("annees", con=engine, if_exists="append", index=False)
print("Chargement de la table df_deparements_adjacents vers MySQL...")
df_deparements_adjacents.to_sql("departements_adjacents", con=engine, if_exists="append", index=False)
print("Chargement de la table unites vers MySQL...")
unites.to_sql("unites", con=engine, if_exists="append", index=False)

# Préparation des données à insérer dans la table police et gendarmerie
sql_unites = pd.read_sql("SELECT id_unite, nom_unite, code_departement FROM unites", con=engine)
sql_perimetres = pd.read_sql("SELECT id_perimetre, libelle_perimetre FROM perimetres", con=engine)

sql_unites['code_departement'] = sql_unites['code_departement'].astype(str)

all_pn = []
for feuille in feuilles:
    if "PN" in feuille:
        df_f = pd.read_excel(xlsx, sheet_name=feuille, header=None)
        df_ext = df_f.iloc[0:3, 2:].transpose()
        df_ext.columns = ['code_departement', 'perimetre', 'nom_unite']
        df_ext['code_departement'] = df_ext['code_departement'].astype(str).str.zfill(2)
        all_pn.append(df_ext)

df_pn_prep = pd.concat(all_pn, ignore_index=True).dropna(subset=['nom_unite'])
police = df_pn_prep.merge(sql_unites, on=['nom_unite', 'code_departement']) \
                   .merge(sql_perimetres, left_on='perimetre', right_on='libelle_perimetre') \
                   [['id_unite', 'id_perimetre']].drop_duplicates(subset=['id_unite'])

police.to_sql("police", con=engine, if_exists="append", index=False)

all_gn = []
for feuille in feuilles:
    if "GN" in feuille:
        df_f = pd.read_excel(xlsx, sheet_name=feuille, header=None)
        df_ext = df_f.iloc[0:2, 2:].transpose()
        df_ext.columns = ['code_departement', 'nom_unite']
        df_ext['code_departement'] = df_ext['code_departement'].astype(str).str.zfill(2)
        all_gn.append(df_ext)

df_gn_prep = pd.concat(all_gn, ignore_index=True).dropna(subset=['nom_unite'])
gendarmerie = df_gn_prep.merge(sql_unites, on=['nom_unite', 'code_departement']) \
                        [['id_unite']].drop_duplicates(subset=['id_unite'])

gendarmerie.to_sql("gendarmerie", con=engine, if_exists="append", index=False)

# Préparation des données pour l'insertion des données relatives aux crimes
all_facts = []

sql_unites = pd.read_sql("SELECT id_unite, nom_unite, code_departement FROM unites", con=engine)
sql_unites['nom_unite'] = sql_unites['nom_unite'].astype(str).str.strip().str.upper()
sql_unites['code_departement'] = sql_unites['code_departement'].astype(str).str.zfill(2)

for feuille in feuilles:
    is_pn = "PN" in feuille
    skip = 3 if is_pn else 2
    annee = int(feuille[-4:])
    
    # 1. On lit toute la feuille SANS sauter de lignes au début
    df_full = pd.read_excel(xlsx, sheet_name=feuille, header=None)
    
    # 2. On extrait les noms d'unités et départements pour le dictionnaire
    depts_excel = df_full.iloc[0, 2:].astype(str).str.zfill(2).values
    noms_excel = df_full.iloc[skip-1, 2:].astype(str).str.strip().str.upper().values
    
    df_correspondance = pd.DataFrame({'nom_unite': noms_excel, 'code_departement': depts_excel})
    mapping = df_correspondance.merge(sql_unites, on=['nom_unite', 'code_departement'], how='inner')
    dict_map_id = dict(zip(mapping['nom_unite'], mapping['id_unite']))
    
    # 3. On prépare les données (lignes après l'en-tête)
    df_data = df_full.iloc[skip:].copy()
    
    # /!\ CRUCIAL : On définit nous-mêmes les noms des colonnes
    # Col 0: Index, Col 1: Libellé, Col 2+: Noms d'unités
    nouvelles_colonnes = ['code_index', 'libelle_ignore'] + list(noms_excel)
    
    # On tronque si df_data a moins de colonnes que prévu (sécurité)
    df_data.columns = nouvelles_colonnes[:df_data.shape[1]]
    
    # 4. Le Melt (on ne garde que code_index et les unités validées par l'ID)
    cols_a_pivoter = [c for c in df_data.columns if c in dict_map_id]
    
    if not cols_a_pivoter:
        print(f"Feuille {feuille} : Toujours aucun match après forçage des colonnes.")
        continue

    df_melted = df_data.melt(
        id_vars=['code_index'], 
        value_vars=cols_a_pivoter,
        var_name='nom_unite', 
        value_name='nombre'
    )
    
    # 5. Mapping ID et Année
    df_melted['id_unite'] = df_melted['nom_unite'].map(dict_map_id)
    df_melted['annee'] = annee
    
    all_facts.append(df_melted)
    print(f"Feuille {feuille} : {len(df_melted)} lignes extraites avec succès.")

# 6. Insertion finale
if all_facts:
    df_final = pd.concat(all_facts, ignore_index=True)
    df_final = df_final.dropna(subset=['id_unite', 'nombre'])
    df_final['nombre'] = pd.to_numeric(df_final['nombre'], errors='coerce').fillna(0).astype(int)
    
    # On filtre les colonnes pour SQL
    df_to_sql = df_final[['nombre', 'annee', 'code_index', 'id_unite']]
    
    print(f"\nTotal prêt : {len(df_to_sql)} lignes.")
    df_to_sql.to_sql("crimes", con=engine, if_exists="append", index=False)
    print("Insertion terminée !")