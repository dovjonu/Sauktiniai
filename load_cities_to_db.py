import sqlite3

DB = "sauktiniai_database.db"
TXT = "cities.txt"

conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS cities")
cur.execute("""
CREATE TABLE cities(
    name TEXT PRIMARY KEY,
    stem1 TEXT,
    stem2 TEXT,
    stem3 TEXT
)
""")

def stems(city: str):
    c = city.lower()
    return (
        c[:-1] if len(c) > 4 else c,
        c[:-2] if len(c) > 5 else c,
        c[:-3] if len(c) > 6 else c
    )

with open(TXT, encoding="utf-8") as f:
    for line in f:
        city = line.strip()
        if not city:
            continue

        s1, s2, s3 = stems(city)

        cur.execute(
            "INSERT INTO cities VALUES(?,?,?,?)",
            (city, s1, s2, s3)
        )

conn.commit()
conn.close()

print("Cities inserted")
