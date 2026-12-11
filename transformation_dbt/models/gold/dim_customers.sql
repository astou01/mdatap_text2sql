SELECT
    c.customer_id,
    c.customer_name,
    COALESCE(cat.customer_category_name, 'Non catégorisé') AS customer_category,
    c.credit_limit,
    c.account_opened_date,
    c.postal_code
FROM {{ ref('stg_customers') }} c
LEFT JOIN {{ source('wwi_bronze', 'customer_categories') }} cat
    ON c.customer_category_id = cat.customer_category_id
    