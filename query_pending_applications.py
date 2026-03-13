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

    # Query the account_applications table for pending applications
    cursor.execute("""
        SELECT id, user_id, status, ai_result, ai_reason
        FROM account_applications
        WHERE status = 'pending_officer';
    """)

    rows = cursor.fetchall()

    print("\nPending Applications:")
    for row in rows:
        print(row)

    # Close the connection
    cursor.close()
    conn.close()

except Exception as e:
    print("Error:", e)