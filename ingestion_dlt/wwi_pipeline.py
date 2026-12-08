import dlt
from dlt.sources.sql_database import sql_database

def load_wwi_to_snowflake():
    # Définition des tables à extraire depuis les schémas Sales et Warehouse de Wide World Importers
    tables_sales = [
        "Customers",
        "Orders",
        "OrderLines",
        "Invoices",
        "InvoiceLines"
    ]
    
    tables_warehouse = [
        "StockItems",
        "StockItemHoldings"
    ]

    # Source 1 : Schéma Sales
    source_sales = sql_database(
        schema="Sales",
        table_names=tables_sales
    )

    # Source 2 : Schéma Warehouse
    source_warehouse = sql_database(
        schema="Warehouse",
        table_names=tables_warehouse
    )

    # Configuration du pipeline vers Snowflake (schéma BRONZE)
    pipeline = dlt.pipeline(
        pipeline_name="wwi_sqlserver_to_snowflake",
        destination="snowflake",
        dataset_name="BRONZE"
    )

    print("Démarrage de l'extraction et du chargement vers Snowflake (BRONZE)...")
    
    # Exécution des chargements (mode replace pour le chargement initial complet)
    info_sales = pipeline.run(source_sales, write_disposition="replace")
    print("Chargement Sales terminé :", info_sales)

    info_warehouse = pipeline.run(source_warehouse, write_disposition="replace")
    print("Chargement Warehouse terminé :", info_warehouse)

if __name__ == "__main__":
    load_wwi_to_snowflake()
