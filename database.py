import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'xgrounded.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    # ── Products ──────────────────────────────────────────────
    cur.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            description TEXT,
            badge       TEXT,
            color_class TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Plans (แพ็กเกจย่อยของแต่ละสินค้า) ──────────────────
    cur.execute('''
        CREATE TABLE IF NOT EXISTS plans (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id  INTEGER NOT NULL,
            name        TEXT    NOT NULL,
            detail      TEXT,
            price       REAL    NOT NULL,
            duration    INTEGER NOT NULL DEFAULT 1,
            is_active   INTEGER DEFAULT 1,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')

    # ── Accounts (บัญชีที่รอแจก) ─────────────────────────────
    cur.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id     INTEGER NOT NULL,
            email       TEXT    NOT NULL,
            password    TEXT    NOT NULL,
            is_used     INTEGER DEFAULT 0,
            used_at     DATETIME,
            order_id    INTEGER,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (plan_id) REFERENCES plans(id)
        )
    ''')

    # ── Orders ───────────────────────────────────────────────
    cur.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id     INTEGER NOT NULL,
            buyer_name  TEXT    NOT NULL,
            buyer_line  TEXT,
            amount      REAL    NOT NULL,
            status      TEXT    DEFAULT 'pending',
            account_id  INTEGER,
            note        TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (plan_id)    REFERENCES plans(id),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    ''')

    conn.commit()
    _seed_data(conn)
    conn.close()
    print("[DB] ✅ Database initialized")

def _seed_data(conn):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] > 0:
        return  # มีข้อมูลแล้ว ไม่ seed ซ้ำ

    products = [
        ("Netflix",         "streaming", "4K Ultra HD · บัญชีแชร์ · ทุกอุปกรณ์",       "ขายดี", "netflix"),
        ("Disney+ Hotstar", "streaming", "Marvel · Star Wars · 4K HDR · บัญชีแชร์",     "ใหม่",  "disney"),
        ("Discord Nitro",   "social",    "Animated Avatar · Boost ฟรี · HD Video",       None,    "discord"),
        ("YouTube Premium", "streaming", "ไม่มีโฆษณา · ดาวน์โหลด · YouTube Music",       None,    "youtube"),
        ("Spotify Premium", "music",     "เพลงไม่จำกัด ไม่มีโฆษณา ทุกอุปกรณ์",           None,    "spotify"),
        ("Prime Video",     "streaming", "หนัง ซีรีส์ 4K · บัญชีแชร์ · จัดส่งทันที",    "ใหม่",  "prime"),
    ]

    plans_data = {
        "Netflix": [
            ("1 เดือน",  "สกรีนเดียว แชร์",         99,  1),
            ("3 เดือน",  "ประหยัด 15%",             249, 3),
            ("6 เดือน",  "ประหยัด 25%",             449, 6),
        ],
        "Disney+ Hotstar": [
            ("1 เดือน",  "Ultra HD แชร์",           79,  1),
            ("3 เดือน",  "ประหยัด 15%",             199, 3),
        ],
        "Discord Nitro": [
            ("Classic 1 เดือน", "50MB Upload",       59,  1),
            ("Full 1 เดือน",    "500MB + 2 Boost",   99,  1),
            ("Full 3 เดือน",    "ประหยัด 15%",       249, 3),
        ],
        "YouTube Premium": [
            ("1 เดือน",  "ไม่มีโฆษณา + YT Music",   69,  1),
            ("3 เดือน",  "ประหยัด 10%",             189, 3),
        ],
        "Spotify Premium": [
            ("1 เดือน",  "ฟังเพลงไม่จำกัด",          59,  1),
            ("3 เดือน",  "ประหยัด 10%",             159, 3),
        ],
        "Prime Video": [
            ("1 เดือน",  "4K Ultra HD แชร์",        69,  1),
            ("3 เดือน",  "ประหยัด 10%",             189, 3),
        ],
    }

    for p in products:
        cur.execute(
            "INSERT INTO products (name,category,description,badge,color_class) VALUES (?,?,?,?,?)", p
        )
        pid = cur.lastrowid
        for pl in plans_data.get(p[0], []):
            cur.execute(
                "INSERT INTO plans (product_id,name,detail,price,duration) VALUES (?,?,?,?,?)",
                (pid, pl[0], pl[1], pl[2], pl[3])
            )

    conn.commit()
    print("[DB] ✅ Seed data inserted")