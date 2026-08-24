import os, secrets, sqlite3, hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

PORT = 6969
DB = Path("primecloud.db")
SECRET = os.getenv("SECRET_KEY") or secrets.token_urlsafe(64)

app = FastAPI(title="PRIMECLOUD Nebula")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user')""")
    con.execute("""CREATE TABLE IF NOT EXISTS servers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        version TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'stopped')""")
    con.commit()
    return con

def pw(s):
    return hashlib.sha256(s.encode()).hexdigest()

@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(PAGE)

@app.post("/register")
def register(username: str = Form(...), password: str = Form(...)):
    con=db()
    try:
        role="admin" if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0 else "user"
        con.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",(username,pw(password),role))
        con.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400,"Username already exists")
    return RedirectResponse("/",303)

@app.post("/server/create")
def create_server(name: str = Form(...), version: str = Form("latest")):
    con=db()
    con.execute("INSERT INTO servers(name,version) VALUES(?,?)",(name,version))
    con.commit()
    return RedirectResponse("/",303)

@app.get("/api/servers")
def servers():
    con=db()
    return [dict(x) for x in con.execute("SELECT * FROM servers ORDER BY id DESC").fetchall()]

PAGE = """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PRIMECLOUD • Nebula</title><style>
*{box-sizing:border-box}body{margin:0;background:#070912;color:#eee;font-family:Inter,Arial,sans-serif}
header{padding:24px 7%;border-bottom:1px solid #20263a;background:#0b0f1c}
.logo{font-size:25px;font-weight:800;color:#8b7cff}.sub{color:#8992aa}.wrap{max-width:1100px;margin:35px auto;padding:0 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}
.card{background:#0e1322;border:1px solid #242b43;border-radius:18px;padding:22px;box-shadow:0 12px 35px #0005}
h1{font-size:34px;margin:0 0 8px}h2{margin-top:0}input,button{width:100%;padding:12px;margin:7px 0;border-radius:10px;border:1px solid #303953;background:#080c17;color:#fff}
button{background:#7667ff;border:0;font-weight:700;cursor:pointer}.server{padding:13px;border:1px solid #252d45;border-radius:12px;margin:10px 0}
small{color:#8d97b0}.status{color:#73e6a5}
</style></head><body><header><div class="logo">🌌 PRIMECLOUD</div><div class="sub">Nebula Minecraft Panel • Port 6969</div></header>
<div class="wrap"><h1>Nebula Control Panel</h1><p class="sub">Minecraft hosting management</p><div class="grid">
<div class="card"><h2>Register</h2><form method="post" action="/register"><input name="username" placeholder="Username" required><input name="password" type="password" placeholder="Password" required><button>Create Account</button></form><small>The first registered account becomes admin.</small></div>
<div class="card"><h2>Create Server</h2><form method="post" action="/server/create"><input name="name" placeholder="Server name" required><input name="version" placeholder="Minecraft version" value="latest"><button>Create Server</button></form></div>
<div class="card"><h2>Servers</h2><div id="servers">Loading...</div></div>
</div></div><script>
fetch('/api/servers').then(r=>r.json()).then(a=>{document.getElementById('servers').innerHTML=a.length?a.map(s=>`<div class="server"><b>${s.name}</b><br><small>${s.version} • <span class="status">${s.status}</span></small></div>`).join(''):'<small>No servers yet.</small>'})
</script></body></html>"""

if __name__ == "__main__":
    db()
    uvicorn.run(app, host="0.0.0.0", port=PORT)
