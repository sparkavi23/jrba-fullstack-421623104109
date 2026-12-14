
import sqlite3

conn = sqlite3.connect("jrba.db")
cursor = conn.cursor()

# Create database tables
with open("schema.sql", "r") as file:
    cursor.executescript(file.read())

# Insert sample records
with open("seed.sql", "r") as file:
    cursor.executescript(file.read())

conn.commit()

# Execute SQL queries
with open("queries.sql", "r") as file:
    sql = file.read()

queries = [q.strip() for q in sql.split(";") if q.strip()]

for i, query in enumerate(queries, 1):
    print("\nQuery", i)
    cursor.execute(query)
    print(cursor.fetchall())

conn.close()

print("\nAll queries executed!")
