SELECT
    order_line_id AS sale_id,
    order_id,
    customer_id,
    product_id,
    order_date,
    YEAR(order_date) AS order_year,
    MONTH(order_date) AS order_month,
    quantity,
    unit_price,
    net_amount,
    gross_amount
FROM {{ ref('stg_sales') }}