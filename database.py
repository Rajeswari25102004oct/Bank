import psycopg2

conn = psycopg2.connect(
    database="TestDB",
    user="postgres",
    password="sql@123",
    host="localhost",
    port="5432"
)

print("Database connected successfully")