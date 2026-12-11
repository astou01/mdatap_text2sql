SELECT
    ol.order_line_id,
    o.order_id,
    o.customer_id,
    ol.stock_item_id AS product_id,
    o.order_date::DATE AS order_date,
    o.expected_delivery_date::DATE AS expected_delivery_date,
    ol.quantity::NUMBER(18, 0) AS quantity,
    ol.unit_price::NUMBER(18, 2) AS unit_price,
    ol.tax_rate::NUMBER(18, 3) AS tax_rate,
    (ol.quantity * ol.unit_price)::NUMBER(18, 2) AS net_amount,
    ((ol.quantity * ol.unit_price) * (1 + ol.tax_rate / 100))::NUMBER(18, 2) AS gross_amount
FROM {{ source('wwi_bronze', 'order_lines') }} ol
INNER JOIN {{ source('wwi_bronze', 'orders') }} o
    ON ol.order_id = o.order_id