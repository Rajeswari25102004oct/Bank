import psycopg2

try:
    # Connect to PostgreSQL database
    conn = psycopg2.connect(
        database="TestDB",
        user="postgres",
        password="sql@123",
        host="localhost",
        port="5432"
    )

    cursor = conn.cursor()

    # Query the users table
    cursor.execute("SELECT * FROM users;")
    rows = cursor.fetchall()

    print("\nUsers Table Data:")
    for row in rows:
        print(row)

    # Close the connection
    cursor.close()
    conn.close()

except Exception as e:
    print("Error:", e)