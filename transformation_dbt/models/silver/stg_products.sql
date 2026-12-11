SELECT
    stock_item_id AS product_id,
    TRIM(stock_item_name) AS product_name,
    COALESCE(NULLIF(TRIM(brand), ''), 'Sans marque') AS brand,
    unit_price::NUMBER(18, 2) AS catalog_unit_price,
    recommended_retail_price::NUMBER(18, 2) AS recommended_retail_price,
    tax_rate::NUMBER(18, 3) AS tax_rate
FROM {{ source('wwi_bronze', 'stock_items') }}
WHERE stock_item_id IS NOT NULL