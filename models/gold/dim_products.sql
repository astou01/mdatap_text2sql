SELECT
    product_id,
    product_name,
    brand,
    catalog_unit_price,
    recommended_retail_price,
    (recommended_retail_price - catalog_unit_price)::NUMBER(18, 2) AS unit_margin_potential,
    tax_rate
FROM {{ ref('stg_products') }}