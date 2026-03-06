import pandas as pd
from sqlalchemy import create_engine
from neo4j import GraphDatabase
import os

# --- CONFIGURATION ---
MYSQL_URL = "mysql+pymysql://root@localhost/bdd_sae"
NEO4J_CONF = {
    "uri": "bolt://localhost:7687",
    "user": "neo4j",
    "password": "password", 
    "database": "saebdd"
}
IMPORT_PATH = "C:/Users/Lucas HC/.Neo4jDesktop2/Data/dbmss/dbms-c8412c7e-658c-45ef-bc5c-db2cc7287c2e/import"

def run_full_migration():
    engine = create_engine(MYSQL_URL)
    
    
    print("--- 1/2 Extraction des données MySQL ---")
    
    queries = {
        'regions': "SELECT code_region, nom_region FROM REGIONS",
        'deps': "SELECT code_departement, nom_departement, code_region FROM DEPARTEMENTS",
        'adjacence': "SELECT code_dept_source, code_dept_voisin FROM DEPARTEMENTS_ADJACENTS",
        'index': "SELECT code_index, libelle FROM INDEX_CRIMES",
        'annees': "SELECT annee FROM ANNEES",
        'perimetres': "SELECT id_perimetre, libelle_perimetre FROM PERIMETRES",
        
        'unites_police': """
            SELECT U.id_unite, U.nom_unite, U.code_departement, P.id_perimetre 
            FROM UNITES U 
            JOIN POLICE P ON U.id_unite = P.id_unite
        """,
        'unites_gn': """
            SELECT U.id_unite, U.nom_unite, U.code_departement 
            FROM UNITES U 
            JOIN GENDARMERIE G ON U.id_unite = G.id_unite
        """
    }

    for name, query in queries.items():
        pd.read_sql(query, engine).to_csv(os.path.join(IMPORT_PATH, f'import_{name}.csv'), index=False)
        print(f"OK : import_{name}.csv")

   
    print("Exportation de la table CRIMES...")
    query_crimes = "SELECT nombre, code_index, id_unite, annee FROM CRIMES"
    first = True
    for chunk in pd.read_sql(query_crimes, engine, chunksize=10000):
        mode = 'w' if first else 'a'
        chunk.to_csv(os.path.join(IMPORT_PATH, 'import_crimes.csv'), index=False, header=first, mode=mode)
        first = False

    
    print("\n--- 2/2 Importation dans Neo4j ---")
    driver = GraphDatabase.driver(NEO4J_CONF["uri"], auth=(NEO4J_CONF["user"], NEO4J_CONF["password"]))
    
    cypher_commands = [
        "MATCH (n) DETACH DELETE n", # Nettoyage initial
        
        # Contraintes
        "CREATE CONSTRAINT IF NOT EXISTS FOR (r:Region) REQUIRE r.code_region IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Departement) REQUIRE d.code_departement IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (u:Unite) REQUIRE u.id_unite IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (i:IndexCrime) REQUIRE i.code_index IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (a:Annee) REQUIRE a.annee IS UNIQUE",

        # Import Géo
        "LOAD CSV WITH HEADERS FROM 'file:///import_regions.csv' AS row "
        "CREATE (:Region {code_region: row.code_region, nom: row.nom_region})",

        "LOAD CSV WITH HEADERS FROM 'file:///import_deps.csv' AS row "
        "MATCH (r:Region {code_region: row.code_region}) "
        "CREATE (d:Departement {code_departement: row.code_departement, nom: row.nom_departement})-[:APPARTIENT_A]->(r)",

        "LOAD CSV WITH HEADERS FROM 'file:///import_adjacence.csv' AS row "
        "MATCH (d1:Departement {code_departement: row.code_dept_source}) "
        "MATCH (d2:Departement {code_departement: row.code_dept_voisin}) "
        "MERGE (d1)-[:A_COTE_DE]-(d2)",

        # Unités, Périmètres et Années
        "LOAD CSV WITH HEADERS FROM 'file:///import_perimetres.csv' AS row "
        "CREATE (:Perimetre {id_perimetre: toInteger(row.id_perimetre), libelle: row.libelle_perimetre})",

        "LOAD CSV WITH HEADERS FROM 'file:///import_unites_police.csv' AS row "
        "MATCH (d:Departement {code_departement: row.code_departement}) "
        "MATCH (p:Perimetre {id_perimetre: toInteger(row.id_perimetre)}) "
        "CREATE (u:Unite:Police {id_unite: toInteger(row.id_unite), nom_unite: row.nom_unite}) "
        "CREATE (u)-[:SITUE_DANS]->(d) "
        "CREATE (u)-[:RELEVE_DE]->(p)",

        "LOAD CSV WITH HEADERS FROM 'file:///import_unites_gn.csv' AS row "
        "MATCH (d:Departement {code_departement: row.code_departement}) "
        "CREATE (u:Unite:Gendarmerie {id_unite: toInteger(row.id_unite), nom_unite: row.nom_unite}) "
        "CREATE (u)-[:SITUE_DANS]->(d)",

        "LOAD CSV WITH HEADERS FROM 'file:///import_annees.csv' AS row "
        "CREATE (:Annee {annee: toInteger(row.annee)})",

        "LOAD CSV WITH HEADERS FROM 'file:///import_index.csv' AS row "
        "CREATE (:IndexCrime {code_index: toInteger(row.code_index), libelle: row.libelle})",

        # Faits (Crimes, noeud Crime central)
        "LOAD CSV WITH HEADERS FROM 'file:///import_crimes.csv' AS row "
        "CALL { WITH row "
        "MATCH (u:Unite {id_unite: toInteger(row.id_unite)}) "
        "MATCH (i:IndexCrime {code_index: toInteger(row.code_index)}) "
        "MATCH (a:Annee {annee: toInteger(row.annee)}) "
        "CREATE (c:Crime {nombre: toInteger(row.nombre)}) "
        "CREATE (u)-[:RECENSE]->(c) "
        "CREATE (c)-[:DURANT]->(a) "
        "CREATE (c)-[:REFERE]->(i) } IN TRANSACTIONS OF 5000 ROWS"
    ]

    try:
        with driver.session(database=NEO4J_CONF["database"]) as session:
            for cmd in cypher_commands:
                session.run(cmd)
        print("\nMigration terminée avec succès !")
    finally:
        driver.close()

if __name__ == "__main__":
    run_full_migration()