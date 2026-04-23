import requests
import sqlite3

BASE = "https://sauktiniai.karys.lt/list.php"

REGIONS = {
    1: "alytaus",
    2: "kauno",
    3: "klaipedos",
    4: "panevezio",
    5: "siauliu",
    6: "vilniaus",
}

session = requests.Session()

db = sqlite3.connect("sauktiniai.db")
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS people(
    region TEXT,
    pos INTEGER,
    code TEXT PRIMARY KEY,
    name TEXT,
    lastname TEXT,
    birth_year INTEGER,
    info TEXT
)
""")


def fetch_range(region_id, start):
    req = requests.Request(
        "GET",
        BASE,
        params={"region": region_id},
        headers={
            "accept": "application/json",
            "range": f"{start}-{start+99}",
            "range-unit": "items",
            "referer": "https://sauktiniai.karys.lt/",
        }
    )

    prepped = session.prepare_request(req)
    resp = session.send(prepped, timeout=30)

    return resp.json()


def fetch_region(region_id, name):
    start = 0
    total = 0

    while True:
        data = fetch_range(region_id, start)

        if not data:
            break

        for p in data:
            cur.execute("""
            INSERT OR REPLACE INTO people
            VALUES(?,?,?,?,?,?,?)
            """, (
                name,
                int(p["pos"]),
                p["number"],
                p["name"],
                p["lastname"],
                int(p["bdate"]),
                p["info"]
            ))

        db.commit()
        total += len(data)
        start += 100

    print(name, total)


for rid, name in REGIONS.items():
    fetch_region(rid, name)

db.close()
print("Done")
