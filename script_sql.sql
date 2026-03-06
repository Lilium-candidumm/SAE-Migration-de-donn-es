CREATE DATABASE IF NOT EXISTS bdd_sae;
USE bdd_sae;

CREATE TABLE IF NOT EXISTS REGIONS(
   code_region VARCHAR(50),
   nom_region VARCHAR(50),
   PRIMARY KEY(code_region)
);

CREATE TABLE IF NOT EXISTS DEPARTEMENTS(
   code_departement VARCHAR(50),
   nom_departement VARCHAR(255),
   code_region VARCHAR(50) NOT NULL,
   PRIMARY KEY(code_departement),
   FOREIGN KEY(code_region) REFERENCES REGIONS(code_region)
);

CREATE TABLE IF NOT EXISTS INDEX_CRIMES(
   code_index INT,
   libelle VARCHAR(255),
   PRIMARY KEY(code_index)
);

CREATE TABLE IF NOT EXISTS ANNEES(
    annee INT,
    PRIMARY KEY(annee)
);

CREATE TABLE IF NOT EXISTS PERIMETRES(
    id_perimetre INT AUTO_INCREMENT,
    libelle_perimetre VARCHAR(50) UNIQUE,
    PRIMARY KEY(id_perimetre)
);

CREATE TABLE IF NOT EXISTS DEPARTEMENTS_ADJACENTS (
    code_dept_source VARCHAR(50),
    code_dept_voisin VARCHAR(50),
    PRIMARY KEY (code_dept_source, code_dept_voisin),
    CONSTRAINT fk_dept_source 
        FOREIGN KEY (code_dept_source) REFERENCES DEPARTEMENTS(code_departement),
    CONSTRAINT fk_dept_voisin 
        FOREIGN KEY (code_dept_voisin) REFERENCES DEPARTEMENTS(code_departement)
);

CREATE TABLE IF NOT EXISTS UNITES(
   id_unite INT NOT NULL AUTO_INCREMENT,
   nom_unite VARCHAR(50),
   code_departement VARCHAR(50) NOT NULL,
   PRIMARY KEY(id_unite),
   FOREIGN KEY(code_departement) REFERENCES DEPARTEMENTS(code_departement)
);

CREATE TABLE IF NOT EXISTS CRIMES(
   id_crime INT NOT NULL AUTO_INCREMENT,
   nombre INT,
   code_index INT NOT NULL,
   id_unite INT NOT NULL,
   annee INT NOT NULL,
   PRIMARY KEY(id_crime),
   FOREIGN KEY(code_index) REFERENCES INDEX_CRIMES(code_index),
   FOREIGN KEY(id_unite) REFERENCES UNITES(id_unite),
   FOREIGN KEY(annee) REFERENCES ANNEES(annee)
);

CREATE TABLE IF NOT EXISTS POLICE(
    id_unite INT,
    id_perimetre INT NOT NULL,
    PRIMARY KEY(id_unite),
    FOREIGN KEY(id_unite) REFERENCES UNITES(id_unite) ON DELETE CASCADE,
    FOREIGN KEY(id_perimetre) REFERENCES PERIMETRES(id_perimetre)
);

CREATE TABLE IF NOT EXISTS GENDARMERIE(
    id_unite INT,
    PRIMARY KEY(id_unite),
    FOREIGN KEY(id_unite) REFERENCES UNITES(id_unite) ON DELETE CASCADE
);