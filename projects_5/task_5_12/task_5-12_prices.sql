SELECT 
    product_id, 
    COUNT(*) AS prices_count
FROM prices
GROUP BY product_id;

SELECT 
    product_id, 
    ROUND(AVG(price), 2) AS avg_price
FROM prices
GROUP BY product_id;

SELECT 
    product_id, 
    MIN(price) AS min_price
FROM prices
GROUP BY product_id;

SELECT 
    product_id, 
    MAX(price) AS max_price
FROM prices
GROUP BY product_id;
