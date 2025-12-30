
import psycopg2

conn = psycopg2.connect(
    host="turntable.proxy.rlwy.net",
    port="32686",
    database="railway",
    user="postgres",
    password="DGJBSaDgSkfjzGwJCBSSCYgiPyqHUYBt"
)

cur = conn.cursor()

cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public';")
tables = cur.fetchall()

print("Tables :", tables)

cur.close()
conn.close()
