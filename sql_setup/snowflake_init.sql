cat << 'EOF' > sql_setup/snowflake_init.sql
-- 1. Création du rôle et de l'entrepôt de calcul (Warehouse)
USE ROLE ACCOUNTADMIN;

CREATE ROLE IF NOT EXISTS WWI_ROLE;
CREATE WAREHOUSE IF NOT EXISTS WWI_WH 
    WITH WAREHOUSE_SIZE = 'XSMALL' 
    AUTO_SUSPEND = 60 
    AUTO_RESUME = TRUE;

-- 2. Création de la base de données et des schémas (Architecture Médaillon)
CREATE DATABASE IF NOT EXISTS WWI_DB;

USE DATABASE WWI_DB;

CREATE SCHEMA IF NOT EXISTS BRONZE; -- Couche de données brutes
CREATE SCHEMA IF NOT EXISTS SILVER; -- Couche nettoyée
CREATE SCHEMA IF NOT EXISTS GOLD;   -- Couche décisionnelle

-- 3. Attribution des privilèges au rôle
GRANT USAGE ON WAREHOUSE WWI_WH TO ROLE WWI_ROLE;
GRANT ALL PRIVILEGES ON DATABASE WWI_DB TO ROLE WWI_ROLE;
GRANT ALL PRIVILEGES ON ALL SCHEMAS IN DATABASE WWI_DB TO ROLE WWI_ROLE;

-- 4. (Optionnel) Création d'un utilisateur dédié pour l'ingestion / dbt
CREATE USER IF NOT EXISTS DLT_USER 
    PASSWORD = 'VotreMotDePasseSecurise123!' 
    DEFAULT_ROLE = WWI_ROLE 
    DEFAULT_WAREHOUSE = WWI_WH;

GRANT ROLE WWI_ROLE TO USER DLT_USER;
EOF