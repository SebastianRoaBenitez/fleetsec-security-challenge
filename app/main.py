import os, sqlite3, logging, jwt, re
from fastapi import FastAPI, Request, Header
from fastapi.responses import JSONResponse, PlainTextResponse
from lxml import etree
import httpx
from pydantic import BaseModel
VULN = os.getenv("VULNERABLE_MODE", "true").lower() == "true"
SECRET = "fleetsec-hardcoded-secret-123" if VULN else os.environ["JWT_SECRET"]

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("fleetsec")
class PIISanitizer(logging.Filter):
    def filter(self, record):
        msg = record.getMessage()
        msg = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL REDACTED]", msg)
        msg = re.sub(r"(?i)(password|doc|token)\s*=\s*\S+", r"\1=[REDACTED]", msg)
        record.msg = msg
        record.args = ()
        return True

if not VULN:
    log.addFilter(PIISanitizer())
app = FastAPI(title="FleetSec API", version="1.0.0")

db = sqlite3.connect(":memory:", check_same_thread=False)
db.execute("CREATE TABLE users(id INTEGER, email TEXT, password TEXT, role TEXT, doc TEXT)")
db.executemany("INSERT INTO users VALUES(?,?,?,?,?)", [
    (1, "admin@fleetsec.co", "Admin123!", "admin", "10000001"),
    (2, "driver@fleetsec.co", "Driver123!", "driver", "10000002"),
])
login_attempts = {}

def current_user(auth: str | None):
    if not auth:
        return None
    token = auth.replace("Bearer ", "")
    try:
        if VULN:
            return jwt.decode(token, options={"verify_signature": False})
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except Exception:
        return None

@app.get("/health")
def health():
    return {"status": "ok", "vulnerable_mode": VULN}
class LoginRequest(BaseModel):
    email: str
    password: str
    doc: str = ""

@app.post("/login")
def login(body: LoginRequest):
    email, password = body.email, body.password
    log.info(f"login email={email} doc={body.doc} password={password}" if VULN else "login attempt email=" + email)
    login_attempts[email] = login_attempts.get(email, 0) + 1
    if not VULN and login_attempts[email] > 5:
        return JSONResponse({"error": "too many attempts"}, 429)
    if VULN:
        q = f"SELECT * FROM users WHERE email='{email}' AND password='{password}'"   # nosec B608 # rama vulnerable intencional, solo activa con VULNERABLE_MODE=true
        row = db.execute(q).fetchone()
    else:
        row = db.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password)).fetchone()
    if not row:
        return JSONResponse({"error": "invalid credentials"}, 401)
    token = jwt.encode({"sub": str(row[0]), "email": row[1], "role": row[3]}, SECRET, algorithm="HS256")
    return {"access_token": token}

@app.get("/users/{user_id}")
def get_user(user_id: int, authorization: str | None = Header(None)):
    user = current_user(authorization)
    if not user:
        return JSONResponse({"error": "unauthorized"}, 401)
    if not VULN and int(user["sub"]) != user_id and user.get("role") != "admin":
        return JSONResponse({"error": "forbidden"}, 403)
    row = db.execute("SELECT id,email,role FROM users WHERE id=?", (user_id,)).fetchone()
    return {"id": row[0], "email": row[1], "role": row[2]} if row else JSONResponse({}, 404)

@app.post("/register")
async def register(req: Request):
    body = await req.json()
    role = body.get("role", "driver") if VULN else "driver"
    db.execute("INSERT INTO users VALUES(?,?,?,?,?)", (99, body.get("email"), body.get("password"), role, body.get("doc", "")))
    return {"email": body.get("email"), "role": role}

@app.get("/fetch")
def fetch(url: str):
    if not VULN and not url.startswith("https://api.fleetsec.co/"):
        return JSONResponse({"error": "url not allowed"}, 403)
    return PlainTextResponse(httpx.get(url, timeout=3).text[:500])

@app.post("/parse-xml")
async def parse_xml(req: Request):
    data = await req.body()
    parser = etree.XMLParser(resolve_entities=VULN, no_network=not VULN, load_dtd=VULN)
    root = etree.fromstring(data, parser)
    return {"parsed": "".join(root.itertext())}

@app.get("/download")
def download(file: str):
    base = os.path.abspath("app/files")
    path = os.path.join(base, file) if VULN else os.path.abspath(os.path.join(base, file))
    if not VULN and not path.startswith(base):
        return JSONResponse({"error": "forbidden"}, 403)
    return PlainTextResponse(open(path).read())