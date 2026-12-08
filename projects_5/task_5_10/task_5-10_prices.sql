SELECT * 
FROM prices 
ORDER BY price DESC 
LIMIT 5;

SELECT * 
FROM prices 
ORDER BY created_at DESC, id DESC 
LIMIT 10;

SELECT * 
FROM prices 
ORDER BY price ASC 
LIMIT 10;

-- 4. Выведите записи из таблицы prices: пропустите первые 20 самых дорогих значений и отобразите следующие (например, 10).
SELECT * 
FROM prices 
ORDER BY price DESC 
OFFSET 20 

