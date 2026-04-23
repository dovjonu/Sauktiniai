import sqlite3
import re
from datetime import datetime

SRC = "sauktiniai_database.db"
DST = "sauktiniai_clean.db"

src = sqlite3.connect(SRC)
dst = sqlite3.connect(DST)

s = src.cursor()
d = dst.cursor()

city_rows = s.execute("SELECT name, stem1, stem2, stem3 FROM cities").fetchall()

d.execute("""
CREATE TABLE people(
    region TEXT,
    pos INTEGER,
    code TEXT PRIMARY KEY,
    name TEXT,
    lastname TEXT,
    birth_year INTEGER,

    info_raw TEXT,
    type TEXT,
    date TEXT,
    place TEXT
)
""")

d.execute("""
CREATE TABLE descriptions(
    type TEXT PRIMARY KEY,
    name TEXT,
    description TEXT
)
""")

d.execute("""INSERT INTO descriptions VALUES
('procedures', 'Šaukimo procedūros vykdomos', 'šaukimo procedūros vykdomos, šiuo metu aktyvių nurodymų nėra, tikrinkite sąrašą kitą penktadienį.'),
('serving', 'Atlieka tarnybą', 'atlieka tarnybą'),
('postponed', 'Tarnyba atidėta', 'privalomoji karo tarnyba atidėta'),
('contact_urgent', 'Skubiai susisiekti', 'privalote skubiai susisiekti arba atvykti į *padalinys*'),
('provide_data', 'Pateikti savo duomenis', 'iki *data* privalote susisiekti ir pateikti savo duomenis *padalinys*'),
('extra_medical_check', 'Papildomai pasitikrinti sveikatą', 'iki *data* privalote papildomai pasitikrinti sveikatą (*padalinys*)'),
('medical_check', 'Atvykti pasitikrinti sveikatos', '*data* privalote atvykti pasitikrinti sveikatos (*padalinys*)'),
('medical_documents', 'Pateikti medicininius dokumentus', 'iki *data* privalote pateikti reikiamus medicininius dokumentus po papildomo ištyrimo (*padalinys*)'),
('selection', 'Atvykti į atranką', '*data* privalote atvykti į atranką (*padalinys*)'),
('arrival', 'Privalote atvykti', '*data* privalote atvykti į *padalinys*'),
('removed', 'Išbrauktas iš karinės įskaitos', 'išbrauktas iš karinės įskaitos'),
('other', 'Kita informacija', '')
""")


date_time = re.compile(r"(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}))?")
until_date = re.compile(r"iki (\d{4}-\d{2}-\d{2})")


def extract_date(text):
    m = date_time.search(text)
    if m:
        if m.group(2):
            return f"{m.group(1)} {m.group(2)}"
        return m.group(1)

    m = until_date.search(text)
    if m:
        return m.group(1)

    return None


def extract_place(text):
    t = text.lower()

    best = None
    best_len = 0

    for name, s1, s2, s3 in city_rows:
        for stem in (s1, s2, s3):
            if stem and stem in t:
                if len(stem) > best_len:
                    best_len = len(stem)
                    best = name

    return best



def classify(info):
    t = info.lower()

    if "šaukimo procedūros vykdomos" in t:
        return "procedures"

    if "atlieka tarnybą" in t:
        return "serving"

    if "atidėta" in t:
        return "postponed"

    if "skubiai susisiekti" in t:
        return "contact_urgent"

    if "pateikti savo duomenis" in t:
        return "provide_data"

    if "papildomai pasitikrinti sveikatą" in t:
        return "extra_medical_check"
    
    if "pasitikrinti sveikatos" in t:
        return "medical_check"

    if "medicininius dokumentus" in t:
        return "medical_documents"

    if "atvykti į atranką" in t:
        return "selection"

    if "privalote atvykti" in t:
        return "arrival"
    
    if "išbrauktas iš karinės įskaitos" in t:
        return "removed"

    return "other"


rows = s.execute("SELECT * FROM people")

for r in rows:
    region,pos,code,name,lastname,year,info = r

    typ = classify(info)
    date = extract_date(info)
    place = extract_place(info)

    d.execute("""
    INSERT INTO people VALUES(?,?,?,?,?,?,?,?,?,?)
    """,(region,pos,code,name,lastname,year,info,typ,date,place))

dst.commit()
src.close()
dst.close()

print("Normalization done")