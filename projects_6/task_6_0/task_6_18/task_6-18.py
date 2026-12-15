import psycopg2
import pandas as pd

connection = None

try:
    
    connection = psycopg2.connect(
        host="localhost",
        port="5435",               
        user="postgres",
        password="student",     
        database="student_task"      
    )
    print("✓ Соединение с PostgreSQL установлено корректно\n")

    query = """
        SELECT 
            pr.id AS price_id,
            p.id AS product_id,
            p.name AS product_name,
            p.category,
            pr.price,
            pr.created_at
        FROM prices pr
        JOIN products p ON pr.product_id = p.id;
    """
    df = pd.read_sql(query, connection)

    # 3. Базовые статистические показатели по столбцу price
    print("=== 3. Основные показатели цен ===")
    metrics = {
        "Среднее значение": df["price"].mean(),
        "Медиана": df["price"].median(),
        "Стандартное отклонение": df["price"].std(),
        "Минимальная цена": df["price"].min(),
        "Максимальная цена": df["price"].max()
    }
    for name, val in metrics.items():
        print(f"{name:25s}: {val:.2f} руб.")

    print("\n=== 4. Квартили и товары дороже Q3 ===")
    q1 = df["price"].quantile(0.25)
    q2 = df["price"].quantile(0.50)
    q3 = df["price"].quantile(0.75)
    iqr = q3 - q1

    print(f"Q1 (25%)  : {q1:.2f} руб.")
    print(f"Q2 (50%)  : {q2:.2f} руб.")
    print(f"Q3 (75%)  : {q3:.2f} руб.")
    print(f"IQR       : {iqr:.2f} руб.")

    expensive_items = df[df["price"] > q3][["product_name", "category", "price"]].drop_duplicates()
    print("\nТовары, цена которых превышает Q3:")
    print(expensive_items.to_string(index=False))

    print("\n=== 5. Статистика по категориям ===")
    by_category = df.groupby("category")["price"].agg(
        count="count",
        mean="mean",
        median="median",
        std="std"
    ).round(2).sort_values("mean", ascending=False)
    print(by_category.to_string())

    print("\n=== 6. Топ-5 товаров с наибольшим разбросом цен ===")
    by_product = df.groupby(["product_id", "product_name"])["price"].agg(
        min_price="min",
        max_price="max"
    ).reset_index()

    by_product["price_diff"] = (by_product["max_price"] - by_product["min_price"]).round(2)
    top5_spread = by_product.sort_values("price_diff", ascending=False).head(5)
    print(top5_spread[["product_name", "min_price", "max_price", "price_diff"]].to_string(index=False))

except Exception as error:
    print(f"Ошибка при работе: {error}")

finally:
    if connection:
        connection.close()
