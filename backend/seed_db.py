"""Create the schema and load demo data. WARNING: drops and recreates all tables."""
import math
import os
import random
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from db import BASE_DIR, get_db_connection

CROPS = [(1, "Rice"), (2, "Potato"), (3, "Onion"), (4, "Mustard"), (5, "Tomato"), (6, "Wheat")]

# id, name, district, distance_km
MANDIS = [
    (1, "Kalyani APMC", "Nadia", 12), (2, "Chakdah APMC", "Nadia", 18),
    (3, "Bethuadahari APMC", "Nadia", 28), (4, "Burdwan APMC", "Purba Bardhaman", 52),
    (5, "Kandi APMC", "Murshidabad", 68), (6, "Champadanga APMC", "Hooghly", 44),
    (7, "Habra APMC", "North 24 Parganas", 34), (8, "Bara Bazar Posta APMC", "Kolkata", 56),
    (9, "Rampurhat APMC", "Birbhum", 118), (10, "Nadia APMC", "Nadia", 22),
]

# crop_id, mandi_id, min, modal, max  (latest-day prices, Rs/quintal)
BASE_PRICES = [
    (1, 1, 2440, 2485, 2520), (1, 2, 2420, 2465, 2500), (1, 3, 2430, 2475, 2510),
    (1, 4, 2460, 2490, 2530), (1, 5, 2450, 2500, 2550),
    (2, 2, 1080, 1130, 1180), (2, 6, 980, 1040, 1090), (2, 3, 940, 980, 1020),
    (3, 7, 5300, 5500, 5700), (3, 8, 4600, 4800, 5100),
    (4, 9, 8200, 8550, 8900), (4, 10, 8000, 8400, 8600),
    (5, 1, 3050, 3280, 3500), (6, 4, 2580, 2640, 2710),
]

DEMO_USERS = [
    ("Demo Farmer", "farmer@xyzmandi.demo", "farmer"),
    ("Demo Trader", "trader@xyzmandi.demo", "trader"),
    ("Demo Admin", "admin@xyzmandi.demo", "admin"),
]
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "Demo@123")


def run_seed():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS price_alerts, prices, mandis, crops, users CASCADE;")
            with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
                cur.execute(f.read())

            pw_hash = generate_password_hash(DEMO_PASSWORD)
            for name, email, role in DEMO_USERS:
                cur.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s,%s,%s,%s);",
                            (name, email, pw_hash, role))
            for cid, name in CROPS:
                cur.execute("INSERT INTO crops (id, name) VALUES (%s,%s);", (cid, name))
            for mid, name, district, dist in MANDIS:
                cur.execute("INSERT INTO mandis (id, name, district, distance_km) VALUES (%s,%s,%s,%s);",
                            (mid, name, district, dist))

            today = date.today()
            for crop_id, mandi_id, lo, modal, hi in BASE_PRICES:
                rng = random.Random(crop_id * 100 + mandi_id)  # deterministic
                for i in range(29, -1, -1):
                    f = 1 - math.sin(i * 0.42) * 0.03 - i * 0.0008 + rng.uniform(-0.004, 0.004)
                    m = round(modal * f)
                    cur.execute(
                        "INSERT INTO prices (crop_id, mandi_id, price_date, min_price, modal_price, max_price) "
                        "VALUES (%s,%s,%s,%s,%s,%s);",
                        (crop_id, mandi_id, today - timedelta(days=i),
                         round(m * lo / modal), m, round(m * hi / modal)))
            # keep serial sequences ahead of the explicit ids inserted above
            cur.execute("SELECT setval('crops_id_seq', (SELECT MAX(id) FROM crops));")
            cur.execute("SELECT setval('mandis_id_seq', (SELECT MAX(id) FROM mandis));")
        conn.commit()
    finally:
        conn.close()
    print("XYZ Mandi database seeded.")


if __name__ == "__main__":
    run_seed()
