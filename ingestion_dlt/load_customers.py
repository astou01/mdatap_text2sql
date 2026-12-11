import dlt
from dlt.sources.sql_database import sql_database

def load_customers():
    source = sql_database(
        schema="Sales",
        table_names=["Customers", "CustomerCategories"]
    )

    pipeline = dlt.pipeline(
        pipeline_name="wwi_sqlserver_to_snowflake",
        destination="snowflake",
        dataset_name="BRONZE"
    )

    info = pipeline.run(source, write_disposition="replace")
    print(info)

if __name__ == "__main__":
    load_customers()
