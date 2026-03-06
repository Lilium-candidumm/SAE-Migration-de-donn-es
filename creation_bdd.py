import sqlalchemy
from sqlalchemy import create_engine, text

def initialiser_et_lancer_sql(filepath, host="localhost", user="root", password=""):
    # 1. Connexion au SERVEUR uniquement (sans base de données)
    # On utilise l'URL vers le moteur mysql, pas vers une db spécifique
    server_url = f"mysql+pymysql://{user}:{password}@{host}/"
    engine = create_engine(server_url)
    
    try:
        with engine.connect() as connection:
            with open(filepath, 'r', encoding='utf-8') as f:
                # On nettoie le contenu (commentaires et lignes vides)
                sql_content = f.read()
                
                # On sépare les commandes par ;
                # Note: Attention si ton script contient des DELIMITER (Triggers/Procedures)
                commands = sql_content.split(';')
                
                print(f"--- Exécution du script : {filepath} ---")
                for command in commands:
                    clean_command = command.strip()
                    if clean_command:
                        # SQLAlchemy exécute chaque ligne (CREATE DATABASE, USE, CREATE TABLE...)
                        connection.execute(text(clean_command))
                        # On commit après chaque instruction importante
                        connection.commit()
            
            print("Base de données et tables créées avec succès.")
            
    except Exception as e:
        print(f"Erreur lors de l'initialisation SQL : {e}")


PATH_SQL = "script_sql.sql"

initialiser_et_lancer_sql(PATH_SQL, user="root", password="")