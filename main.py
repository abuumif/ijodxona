import asyncio, hashlib, hmac, json, os, time
from urllib.parse import parse_qsl
import httpx, psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse

TOKEN, ADMIN = os.environ["BOT_TOKEN"], int(os.environ["ADMIN_ID"])
SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()[:32]
app = FastAPI()

def query(sql, a):
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, row_factory=dict_row, prepare_threshold=None) as c:
        cur = c.execute(sql.replace("?", "%s"), a or None)
        return (cur.fetchall() if cur.description else []), cur.rowcount
def run(sql, *a): return query(sql, a)[1]
def rows(sql, *a): return query(sql, a)[0]
for t in ["users(id BIGINT PRIMARY KEY, name TEXT)",
          "authors(id SERIAL PRIMARY KEY, name TEXT UNIQUE, bio TEXT)",
          "works(id SERIAL PRIMARY KEY, author_id INT, type TEXT, title TEXT, body TEXT, status TEXT, user_id BIGINT)",
          "likes(user_id BIGINT, work_id INT, PRIMARY KEY(user_id, work_id))"]:
    run("CREATE TABLE IF NOT EXISTS " + t)
def seen(uid, name):
    run("INSERT INTO users VALUES(?,?) ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name", uid, name)
def author(name, bio=""):
    run("INSERT INTO authors(name,bio) VALUES(?,?) ON CONFLICT (name) DO NOTHING", name, bio)
    return rows("SELECT id FROM authors WHERE name=?", name)[0]["id"]

author("Alisher Navoiy", "Buyuk shoir va mutafakkir (1441–1501).")
author("Zahiriddin Muhammad Bobur", "Shoir va davlat arbobi (1483–1530).")
author("Usmon Azim", "Oʻzbekiston xalq shoiri.")
if not rows("SELECT 1 FROM works"):
    run("INSERT INTO works(author_id,type,title,body,status,user_id) VALUES(?,?,?,?,'ok',0)",
        author("Namuna"), "sheʼr", "Ilk sahifa", "Oq sahifa ochildi tongda,\nSoʻz kutadi jimgina.\nBir satr yoz — qolsin senda,\nBir satr qolsin menga.")

async def tg(method, **data):
    async with httpx.AsyncClient(timeout=20) as h:
        return (await h.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=data)).json()

def check(init):
    d = dict(parse_qsl(init, keep_blank_values=True)); h = d.pop("hash", "")
    s = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    ok = hmac.compare_digest(hmac.new(key, s.encode(), hashlib.sha256).hexdigest(), h)
    if not ok or time.time() - int(d.get("auth_date", 0)) > 86400:
        raise HTTPException(401)
    return json.loads(d["user"])

async def broadcast(text):
    sent = 0
    for u in rows("SELECT id FROM users"):
        r = await tg("sendMessage", chat_id=u["id"], text=text)
        if r.get("error_code") == 429:
            await asyncio.sleep(r["parameters"]["retry_after"])
            r = await tg("sendMessage", chat_id=u["id"], text=text)
        sent += bool(r.get("ok")); await asyncio.sleep(0.05)
    await tg("sendMessage", chat_id=ADMIN, text=f"Xabar {sent} kishiga yetib bordi.")

@app.post("/api/{action}")
async def api(action: str, req: Request):
    u = check(req.headers.get("x-init-data", "")); uid = u["id"]; admin = uid == ADMIN
    seen(uid, u.get("first_name", ""))
    d = await req.json(); a = action
    if a == "list":
        return ({"admin": admin,
          "authors": rows("SELECT * FROM authors ORDER BY name"),
          "works": rows("""SELECT w.id,w.type,w.title,w.body,w.author_id,a.name author,
            (SELECT COUNT(*) FROM likes WHERE work_id=w.id) likes,
            EXISTS(SELECT 1 FROM likes WHERE work_id=w.id AND user_id=?) AS liked
            FROM works w JOIN authors a ON a.id=w.author_id WHERE status='ok' ORDER BY w.id DESC""", uid)})
    if a == "like":
        if not run("DELETE FROM likes WHERE user_id=? AND work_id=?", uid, int(d["id"])):
            run("INSERT INTO likes VALUES(?,?)", uid, int(d["id"]))
    elif a == "add":
        title, body = d.get("title", "").strip()[:150], d.get("body", "").strip()[:20000]
        name = d.get("author", "").strip()[:80] if admin else f'{u.get("first_name","Muallif")[:60]} · {uid}'
        if not (title and body and name): raise HTTPException(400)
        kind = "hikoya" if d.get("type") == "hikoya" else "sheʼr"
        run("INSERT INTO works(author_id,type,title,body,status,user_id) VALUES(?,?,?,?,?,?)",
            author(name), kind, title, body, "ok" if admin else "wait", uid)
        if not admin: await tg("sendMessage", chat_id=ADMIN, text=f"Yangi asar tekshiruvda: {title}")
    elif a == "donate":
        n = max(1, min(int(d["stars"]), 10000))
        r = await tg("createInvoiceLink", title="Adabiyotga hissa", description="Loyihani qoʻllab-quvvatlash",
                     payload="donate", currency="XTR", prices=[{"label": "Hissa", "amount": n}])
        return ({"link": r.get("result")})
    elif not admin:
        raise HTTPException(403)
    elif a == "pending":
        return ({"users": len(rows("SELECT id FROM users")),
          "works": rows("SELECT w.*,a.name author FROM works w JOIN authors a ON a.id=w.author_id WHERE status='wait'")})
    elif a == "review":
        if d["ok"]: run("UPDATE works SET status='ok' WHERE id=?", int(d["id"]))
        else: run("DELETE FROM works WHERE id=?", int(d["id"]))
    elif a == "delete":
        run("DELETE FROM works WHERE id=?", int(d["id"]))
    elif a == "broadcast" and d.get("text", "").strip():
        await broadcast(d["text"][:4000])
    return ({"ok": True})

@app.post("/webhook")
async def webhook(req: Request):
    if req.headers.get("x-telegram-bot-api-secret-token") != SECRET:
        raise HTTPException(403)
    up = await req.json()
    URL = "https://" + req.headers["host"]
    if q := up.get("pre_checkout_query"):
        await tg("answerPreCheckoutQuery", pre_checkout_query_id=q["id"], ok=True)
    m = up.get("message")
    if not m: return {"ok": True}
    cid, text = m["chat"]["id"], m.get("text", "")
    if m["chat"]["type"] != "private": return {"ok": True}
    if p := m.get("successful_payment"):
        await tg("sendMessage", chat_id=cid, text="Hissangiz uchun rahmat! 🌿")
        await tg("sendMessage", chat_id=ADMIN, text=f"Donat: {p['total_amount']} Stars\nID: {p['telegram_payment_charge_id']}")
    elif text.startswith(("/paysupport", "/terms")):
        await tg("sendMessage", chat_id=cid, text="Donat ixtiyoriy. Savol yoki qaytarish boʻyicha shu botga /yordam va xabaringizni yozing.")
    elif text.startswith("/yordam"):
        await tg("sendMessage", chat_id=ADMIN, text=f"{cid}: {text}")
        await tg("sendMessage", chat_id=cid, text="Xabaringiz adminga yuborildi.")
    elif text.startswith("/start"):
        seen(cid, m["chat"].get("first_name", ""))
        await tg("sendMessage", chat_id=cid, text="Assalomu alaykum! Sheʼr va hikoyalar olamiga xush kelibsiz. 📖",
            reply_markup={"inline_keyboard": [[{"text": "📚 Kutubxonani ochish", "web_app": {"url": URL}}]]})
    return {"ok": True}

@app.get("/setup")
async def setup(req: Request):
    URL = "https://" + req.headers["host"]
    r = await tg("setWebhook", url=URL + "/webhook", secret_token=SECRET)
    await tg("setChatMenuButton", menu_button={"type": "web_app", "text": "Kutubxona", "web_app": {"url": URL}})
    return {"tayyor": r.get("ok")}

@app.get("/")
def index():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))
