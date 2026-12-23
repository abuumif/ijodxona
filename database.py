import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH = "ijodxona.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS authors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER UNIQUE,
        name TEXT NOT NULL,
        bio TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS works (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        category TEXT NOT NULL CHECK(category IN ('sher', 'hikoya')),
        views INTEGER DEFAULT 0,
        likes INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(author_id) REFERENCES authors(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS likes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        work_id INTEGER NOT NULL,
        user_key TEXT NOT NULL,
        UNIQUE(work_id, user_key)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookmarks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        work_id INTEGER NOT NULL,
        user_key TEXT NOT NULL,
        UNIQUE(work_id, user_key)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        work_id INTEGER NOT NULL,
        author_name TEXT NOT NULL,
        text TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        text TEXT NOT NULL,
        link TEXT DEFAULT '',
        active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)

    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("donate_card", "8600 0000 0000 0000"))
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("donate_holder", "Ijodxona loyihasi"))
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("donate_note", "Ijodkorlar va loyiha rivoji uchun qo‘llab-quvvatlang"))

    cur.execute("SELECT COUNT(*) as cnt FROM works")
    if cur.fetchone()["cnt"] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur.execute("INSERT INTO authors (tg_id, name, bio, created_at) VALUES (?, ?, ?, ?)",
                    (1001, "Sardor Aliyev", "She’r va falsafiy qaydlar muallifi.", now))
        a1 = cur.lastrowid
        cur.execute("INSERT INTO authors (tg_id, name, bio, created_at) VALUES (?, ?, ?, ?)",
                    (1002, "Dilnoza Karimova", "Qisqa hikoyalar muallifi.", now))
        a2 = cur.lastrowid

        cur.execute("""
            INSERT INTO works (author_id, title, content, category, views, likes, created_at)
            VALUES (?, ?, ?, ?, 184, 51, ?)
        """, (a1, "Eski daftardagi kuz",
              "Sarg‘aygan varoqlar shivirlar asta,\nQalamim uchida qoldi bir nafas.\nKuz keldi, xotira bo‘ldi bir dasta,\nYurakda jimlikdan o‘zga sado yo‘q...\n\nYomg‘irlar yuvadi ko‘cha changini,\nAmmo o‘chirmaydi dilning rangini.",
              "sher", now))

        cur.execute("""
            INSERT INTO works (author_id, title, content, category, views, likes, created_at)
            VALUES (?, ?, ?, ?, 129, 34, ?)
        """, (a2, "Chiroq tagidagi xat",
              "Kechki soat o‘n birlarda qari soatning chiqillashi xonani butunlay qoplab oldi. Stol ustidagi sariq chiroq ostida uch yil oldin yozilgan, lekin hech qachon jo‘natilmagan xat yotardi.\n\nU xatni ochmadi. Shunchaki ustiga yana bir satr yozdi: «Ba’zi so‘zlar aytilmagani uchun ham abadiy yashaydi.»",
              "hikoya", now))

        cur.execute("""
            INSERT INTO works (author_id, title, content, category, views, likes, created_at)
            VALUES (?, ?, ?, ?, 96, 22, ?)
        """, (a1, "Shahar chiroqlari",
              "Osmonning etagida yulduzlar so‘nar,\nPastda esa uyg‘onar minglab deraza.\nHar bir uy ichida bir qissa yashar,\nHar bir yurak — o‘ziga yarasha jazo.",
              "sher", now))

        cur.execute("""
            INSERT INTO ads (title, text, link, active, created_at)
            VALUES (?, ?, ?, 1, ?)
        """, ("Ijodxona taklifi", "O‘z she’r yoki hikoyangizni yuklang, mualliflar javonida o‘z sahifangizni yarating!", "", now))

    conn.commit()
    conn.close()

def get_setting(key: str, default: str = "") -> str:
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_setting(key: str, value: str):
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def get_or_create_author(name: str, tg_id: Optional[int] = None, bio: str = "") -> int:
    conn = get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    name = name.strip()
    if tg_id:
        row = conn.execute("SELECT id FROM authors WHERE tg_id = ?", (tg_id,)).fetchone()
        if row:
            conn.execute("UPDATE authors SET name = ? WHERE id = ?", (name, row["id"]))
            conn.commit()
            conn.close()
            return row["id"]
    row = conn.execute("SELECT id FROM authors WHERE lower(name) = lower(?)", (name,)).fetchone()
    if row:
        conn.close()
        return row["id"]
    cur = conn.execute("INSERT INTO authors (tg_id, name, bio, created_at) VALUES (?, ?, ?, ?)",
                       (tg_id, name, bio, now))
    aid = cur.lastrowid
    conn.commit()
    conn.close()
    return aid
