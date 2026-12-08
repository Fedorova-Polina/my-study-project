import psycopg2

try:
    connection = psycopg2.connect(
        host="localhost",
        port="5435",          
        user="postgres",      
        password="student",  
        database="student_task"   
    )

    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM products LIMIT 5;")
        rows = cursor.fetchall()

        print("Успешное подключение! Результат запроса:")
        for row in rows:
            print(row)

except Exception as error:
    print(f"Ошибка при работе с PostgreSQL: {error}")

finally:
    if 'connection' in locals() and connection:
        connection.close()
