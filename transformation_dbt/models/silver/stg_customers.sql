SELECT
    customer_id,
    TRIM(customer_name) AS customer_name,
    customer_category_id,
    credit_limit,
    account_opened_date::DATE AS account_opened_date,
    delivery_postal_code AS postal_code
FROM {{ source('wwi_bronze', 'customers') }}
WHERE customer_id IS NOT NULL