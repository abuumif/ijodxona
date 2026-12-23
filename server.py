import os
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

import database as db

load_dotenv()
db.init_db()

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

app = FastAPI(title="Ijodxona API")
app.mount("/static", StaticFiles(directory="web"), name="static")

class WorkCreate(BaseModel):
    author_name: str
    tg_id: Optional[int] = None
    title: str
    content: str
    category: str

class CommentCreate(BaseModel):
    author_name: str
    text: str

class TogglePayload(BaseModel):
    user_key: str

class AdCreate(BaseModel):
    admin_id: int
    title: str
    text: str
    link: Optional[str] = ""

class DonateUpdate(BaseModel):
    admin_id: int
    card_number: str
    holder: Optional[str] = ""
    note: Optional[str] = ""

@app.get("/")
async def index():
    return FileResponse("web/index.html")

@app.get("/api/meta")
async def meta():
    return {
        "donate_card": db.get_setting("donate_card"),
        "donate_holder": db.get_setting("donate_holder"),
        "donate_note": db.get_setting("donate_note"),
        "admin_id": ADMIN_ID,
    }

@app.get("/api/works")
async def list_works(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort: str = Query("popular"),
    author_id: Optional[int] = Query(None),
    saved_by: Optional[str] = Query(None),
):
    conn = db.get_conn()
    sql = """
        SELECT w.*, a.name as author_name,
               (SELECT COUNT(*) FROM comments c WHERE c.work_id = w.id) as comments_count
        FROM works w
        JOIN authors a ON a.id = w.author_id
        WHERE 1=1
    """
    params = []
    if category in ("sher", "hikoya"):
        sql += " AND w.category = ?"
        params.append(category)
    if author_id:
        sql += " AND w.author_id = ?"
        params.append(author_id)
    if saved_by:
        sql += " AND w.id IN (SELECT work_id FROM bookmarks WHERE user_key = ?)"
        params.append(saved_by)
    if search:
        s = f"%{search.strip()}%"
        sql += " AND (w.title LIKE ? OR w.content LIKE ? OR a.name LIKE ?)"
        params.extend([s, s, s])

    if sort == "popular":
        sql += " ORDER BY (w.likes * 3 + w.views) DESC, w.id DESC"
    elif sort == "likes":
        sql += " ORDER BY w.likes DESC, w.id DESC"
    elif sort == "views":
        sql += " ORDER BY w.views DESC, w.id DESC"
    else:
        sql += " ORDER BY w.id DESC"

    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return rows

@app.get("/api/works/{work_id}")
async def get_work(work_id: int, user_key: str = Query("guest")):
    conn = db.get_conn()
    conn.execute("UPDATE works SET views = views + 1 WHERE id = ?", (work_id,))
    conn.commit()
    row = conn.execute("""
        SELECT w.*, a.name as author_name, a.bio as author_bio
        FROM works w JOIN authors a ON a.id = w.author_id
        WHERE w.id = ?
    """, (work_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Asar topilmadi")
    comments = [dict(c) for c in conn.execute(
        "SELECT * FROM comments WHERE work_id = ? ORDER BY id DESC", (work_id,)
    ).fetchall()]
    liked = conn.execute("SELECT 1 FROM likes WHERE work_id = ? AND user_key = ?", (work_id, user_key)).fetchone() is not None
    saved = conn.execute("SELECT 1 FROM bookmarks WHERE work_id = ? AND user_key = ?", (work_id, user_key)).fetchone() is not None
    conn.close()
    d = dict(row)
    d["comments"] = comments
    d["liked"] = liked
    d["saved"] = saved
    return d

@app.post("/api/works")
async def create_work(payload: WorkCreate):
    if payload.category not in ("sher", "hikoya"):
        raise HTTPException(status_code=400, detail="Kategoriya noto'g'ri")
    if not payload.author_name.strip() or not payload.title.strip() or not payload.content.strip():
        raise HTTPException(status_code=400, detail="Barcha maydonlarni to'ldiring")
    author_id = db.get_or_create_author(payload.author_name, tg_id=payload.tg_id)
    conn = db.get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.execute("""
        INSERT INTO works (author_id, title, content, category, views, likes, created_at)
        VALUES (?, ?, ?, ?, 0, 0, ?)
    """, (author_id, payload.title.strip(), payload.content.strip(), payload.category, now))
    wid = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": wid, "status": "ok"}

@app.post("/api/works/{work_id}/like")
async def toggle_like(work_id: int, payload: TogglePayload):
    conn = db.get_conn()
    ex = conn.execute("SELECT id FROM likes WHERE work_id = ? AND user_key = ?", (work_id, payload.user_key)).fetchone()
    if ex:
        conn.execute("DELETE FROM likes WHERE id = ?", (ex["id"],))
        conn.execute("UPDATE works SET likes = MAX(0, likes - 1) WHERE id = ?", (work_id,))
        liked = False
    else:
        conn.execute("INSERT INTO likes (work_id, user_key) VALUES (?, ?)", (work_id, payload.user_key))
        conn.execute("UPDATE works SET likes = likes + 1 WHERE id = ?", (work_id,))
        liked = True
    conn.commit()
    likes = conn.execute("SELECT likes FROM works WHERE id = ?", (work_id,)).fetchone()["likes"]
    conn.close()
    return {"liked": liked, "likes": likes}

@app.post("/api/works/{work_id}/bookmark")
async def toggle_bookmark(work_id: int, payload: TogglePayload):
    conn = db.get_conn()
    ex = conn.execute("SELECT id FROM bookmarks WHERE work_id = ? AND user_key = ?", (work_id, payload.user_key)).fetchone()
    if ex:
        conn.execute("DELETE FROM bookmarks WHERE id = ?", (ex["id"],))
        saved = False
    else:
        conn.execute("INSERT INTO bookmarks (work_id, user_key) VALUES (?, ?)", (work_id, payload.user_key))
        saved = True
    conn.commit()
    conn.close()
    return {"saved": saved}

@app.post("/api/works/{work_id}/comments")
async def add_comment(work_id: int, payload: CommentCreate):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Izoh bo'sh bo'lmasin")
    conn = db.get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO comments (work_id, author_name, text, created_at) VALUES (?, ?, ?, ?)",
                 (work_id, (payload.author_name or "Mehmon").strip(), payload.text.strip(), now))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.get("/api/authors")
async def list_authors():
    conn = db.get_conn()
    rows = [dict(r) for r in conn.execute("""
        SELECT a.*, COUNT(w.id) as works_count,
               COALESCE(SUM(w.likes), 0) as total_likes,
               COALESCE(SUM(w.views), 0) as total_views
        FROM authors a LEFT JOIN works w ON w.author_id = a.id
        GROUP BY a.id ORDER BY total_likes DESC, works_count DESC
    """).fetchall()]
    conn.close()
    return rows

@app.get("/api/ads")
async def list_ads():
    conn = db.get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM ads WHERE active = 1 ORDER BY id DESC").fetchall()]
    conn.close()
    return rows

@app.post("/api/admin/ads")
async def create_ad(payload: AdCreate):
    if ADMIN_ID and payload.admin_id != ADMIN_ID:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")
    conn = db.get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO ads (title, text, link, active, created_at) VALUES (?, ?, ?, 1, ?)",
                 (payload.title.strip(), payload.text.strip(), (payload.link or "").strip(), now))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.delete("/api/admin/ads/{ad_id}")
async def delete_ad(ad_id: int, admin_id: int = Query(...)):
    if ADMIN_ID and admin_id != ADMIN_ID:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")
    conn = db.get_conn()
    conn.execute("DELETE FROM ads WHERE id = ?", (ad_id,))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.post("/api/admin/donate")
async def update_donate(payload: DonateUpdate):
    if ADMIN_ID and payload.admin_id != ADMIN_ID:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")
    db.set_setting("donate_card", payload.card_number.strip())
    if payload.holder is not None:
        db.set_setting("donate_holder", payload.holder.strip())
    if payload.note is not None:
        db.set_setting("donate_note", payload.note.strip())
    return {"status": "ok"}
