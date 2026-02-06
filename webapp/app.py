from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, make_response
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os, base64, hashlib, re, secrets, smtplib
import redis
import requests
try:
    import stripe
except Exception:
    stripe = None
from datetime import datetime, timedelta

# Metrics (Phase 6)
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time
from email.message import EmailMessage

load_dotenv()

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "user_data")
DB_PATH = os.path.join(DATA_DIR, "temto.db")

# Internal shared secret for bot -> web writes
INTERNAL_TOKEN = os.environ.get("TEMTO_INTERNAL_TOKEN", "")

# Prometheus metrics (Phase 6)
HTTP_REQUESTS_TOTAL = Counter("temto_http_requests_total", "Total HTTP requests", ["method", "path", "status"])
HTTP_REQUEST_LATENCY = Histogram("temto_http_request_latency_seconds", "Request latency", ["path"])
SIGNALS_WRITTEN_TOTAL = Counter("temto_signals_written_total", "Signals created via internal API")

@app.before_request
def _temto_rate_limit():
    # Skip static + health
    if request.path.startswith("/static/") or request.path == "/healthz":
        return None

    p = request.path

    if p == "/login":
        return rate_limit_or_429("login", RL_LOGIN_PER_IP)
    if p == "/register":
        return rate_limit_or_429("register", RL_REGISTER_PER_IP)
    if p == "/forgot-password":
        return rate_limit_or_429("forgot", RL_FORGOT_PER_IP)
    if p == "/reset-password":
        return rate_limit_or_429("reset", RL_RESET_PER_IP)
    if p.startswith("/signals/"):
        return rate_limit_or_429("signal_detail", RL_SIGNAL_DETAIL_PER_IP)
    if p == "/signals":
        return rate_limit_or_429("signals", RL_SIGNALS_PER_IP)
    if p == "/api/me":
        return rate_limit_or_429("api_me", RL_API_ME_PER_IP)
    if p.startswith("/billing"):
        return rate_limit_or_429("billing", RL_BILLING_PER_IP)
    if p == "/stripe/webhook":
        return rate_limit_or_429("stripe_webhook", RL_STRIPE_WEBHOOK_PER_IP)
    if p.startswith("/admin") or p.startswith("/support"):
        return rate_limit_or_429("admin", RL_ADMIN_PER_IP)

    return None

@app.before_request
def _temto_metrics_start():
    # store start time for latency histogram
    try:
        from flask import g
        g._temto_start_time = time.time()
    except Exception:
        pass


@app.after_request
def _temto_security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    csp = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    resp.headers.setdefault("Content-Security-Policy", csp)
    
    # Metrics
    try:
        from flask import g
        path = request.path
        status = getattr(resp, 'status_code', 0)
        HTTP_REQUESTS_TOTAL.labels(request.method, path, str(status)).inc()
        if hasattr(g, '_temto_start_time'):
            HTTP_REQUEST_LATENCY.labels(path).observe(max(0.0, time.time() - g._temto_start_time))
    except Exception:
        pass
    return resp


# IMPORTANT: Change in production (or set env TEMTO_WEB_SECRET)
TEMTO_ENV = os.environ.get("TEMTO_ENV", "development").strip().lower()
TEMTO_OPEN_REGISTRATION = os.environ.get("TEMTO_OPEN_REGISTRATION", "0").strip().lower() in ("1","true","yes","on")
TEMTO_REQUIRE_EMAIL_VERIFY = os.environ.get("TEMTO_REQUIRE_EMAIL_VERIFY", "1").strip().lower() in ("1","true","yes","on")
SIGNALS_FREE_LIMIT = int(os.environ.get("SIGNALS_FREE_LIMIT", "5") or "5")
SIGNALS_SEARCH_MAX = int(os.environ.get("SIGNALS_SEARCH_MAX", "50") or "50")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_ENABLED = bool(TELEGRAM_BOT_TOKEN)

# --- Abuse protection (Phase 4.5) ---
RATE_LIMIT_ENABLED = os.environ.get("RATE_LIMIT_ENABLED", "1").strip() != "0"
RATE_LIMIT_WINDOW_SEC = int(os.environ.get("RATE_LIMIT_WINDOW_SEC", "60") or "60")

# Per-IP limits (per window)
RL_LOGIN_PER_IP = int(os.environ.get("RL_LOGIN_PER_IP", "10") or "10")
RL_REGISTER_PER_IP = int(os.environ.get("RL_REGISTER_PER_IP", "10") or "10")
RL_FORGOT_PER_IP = int(os.environ.get("RL_FORGOT_PER_IP", "5") or "5")
RL_RESET_PER_IP = int(os.environ.get("RL_RESET_PER_IP", "10") or "10")
RL_SIGNALS_PER_IP = int(os.environ.get("RL_SIGNALS_PER_IP", "120") or "120")
RL_SIGNAL_DETAIL_PER_IP = int(os.environ.get("RL_SIGNAL_DETAIL_PER_IP", "240") or "240")
RL_API_ME_PER_IP = int(os.environ.get("RL_API_ME_PER_IP", "120") or "120")
RL_BILLING_PER_IP = int(os.environ.get("RL_BILLING_PER_IP", "30") or "30")
RL_STRIPE_WEBHOOK_PER_IP = int(os.environ.get("RL_STRIPE_WEBHOOK_PER_IP", "300") or "300")
RL_ADMIN_PER_IP = int(os.environ.get("RL_ADMIN_PER_IP", "120") or "120")

# Optional Redis (recommended in production)
REDIS_URL = os.environ.get("REDIS_URL", "").strip()

NOTIFY_EMAIL_ON_SIGNAL = os.environ.get("NOTIFY_EMAIL_ON_SIGNAL", "1").strip().lower() in ("1","true","yes","on")




# REQUIRED in production
if TEMTO_ENV == "production":
    if not os.environ.get("TEMTO_WEB_SECRET") or os.environ.get("TEMTO_WEB_SECRET","").strip() in ("", "CHANGE_ME_NOW"):
        raise RuntimeError("TEMTO_WEB_SECRET must be set in production.")
    if not os.environ.get("TEMTO_CRED_SECRET") or len(os.environ.get("TEMTO_CRED_SECRET","").strip()) < 16:
        raise RuntimeError("TEMTO_CRED_SECRET must be set (strong) in production.")
    if not os.environ.get("APP_BASE_URL"):
        raise RuntimeError("APP_BASE_URL must be set in production.")

app.secret_key = os.environ.get("TEMTO_WEB_SECRET", "CHANGE_ME_NOW")

# Session cookie hardening
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Set Secure only when behind HTTPS proxy (X-Forwarded-Proto=https)
# Flask will still send cookies; reverse proxy should terminate TLS.
# We toggle per-request in after_request below.

REDIS_URL = os.environ.get("REDIS_URL", "").strip()

_redis = None
if REDIS_URL:
    try:
        _redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
        _redis.ping()
        print("[TEMTO] Redis connected for rate limiting.")
    except Exception as e:
        print("[TEMTO] Redis unavailable, falling back to in-memory rate limit:", e)
        _redis = None

# Stripe Billing (Phase 4.2)
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "").strip()
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip()
STRIPE_PRICE_PRO = os.environ.get("STRIPE_PRICE_PRO", "").strip()
STRIPE_PRICE_PRO_YEARLY = os.environ.get("STRIPE_PRICE_PRO_YEARLY", "").strip()
STRIPE_SUCCESS_URL = os.environ.get("STRIPE_SUCCESS_URL", "").strip()
STRIPE_CANCEL_URL = os.environ.get("STRIPE_CANCEL_URL", "").strip()


def stripe_enabled():
    return stripe is not None and STRIPE_SECRET_KEY and (STRIPE_PRICE_PRO or STRIPE_PRICE_PRO_YEARLY)

if stripe is not None and STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY




DB = "user_data/temto_auth.db"

# Default Admin (auto-created on first start if DB is empty)
ADMIN_EMAIL = os.environ.get("TEMTO_ADMIN_EMAIL", "admin@local").lower().strip()
ADMIN_PASSWORD = os.environ.get("TEMTO_ADMIN_PASSWORD", "admin")

# Encryption key for stored API credentials (recommended)
# If cryptography is installed, we use Fernet. Otherwise we fall back to weak obfuscation.
TEMTO_CRED_SECRET = os.environ.get("TEMTO_CRED_SECRET", "").strip()

PLAN_LIMITS = {
    "free": {"history": 50, "api": 50},
    "pro": {"history": 500, "api": 500},
    "admin": {"history": 2000, "api": 2000},
}


# Simple in-memory rate limit buckets (OK for single-process local; Phase 3: Redis)
_RATE_BUCKETS = {}  # key -> (count, reset_epoch)

def rate_limit(key: str, limit: int, window_seconds: int):
    """
    Rate limit helper.
    - If REDIS_URL is configured, uses Redis INCR + EXPIRE (multi-process safe).
    - Otherwise falls back to in-memory map (single-process only).
    """
    if _redis is not None:
        try:
            rk = f"rl:{key}"
            count = _redis.incr(rk)
            if count == 1:
                _redis.expire(rk, window_seconds)
            if count > limit:
                ttl = _redis.ttl(rk)
                return False, int(ttl if ttl and ttl > 0 else window_seconds)
            return True, 0
        except Exception:
            # fall back to memory
            pass

    now = int(datetime.utcnow().timestamp())
    count, reset = _RATE_BUCKETS.get(key, (0, now + window_seconds))
    if now > reset:
        count, reset = 0, now + window_seconds
    if count >= limit:
        return False, reset - now
    _RATE_BUCKETS[key] = (count + 1, reset)
    return True, 0

def password_policy(pw: str):
    pw = pw or ""
    if len(pw) < 10:
        return False, "Mindestens 10 Zeichen."
    if not re.search(r"[A-Z]", pw):
        return False, "Mindestens 1 Großbuchstabe."
    if not re.search(r"[a-z]", pw):
        return False, "Mindestens 1 Kleinbuchstabe."
    if not re.search(r"[0-9]", pw):
        return False, "Mindestens 1 Zahl."
    if not re.search(r"[^A-Za-z0-9]", pw):
        return False, "Mindestens 1 Sonderzeichen."
    return True, ""


def db():
    os.makedirs(DATA_DIR, exist_ok=True)
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA foreign_keys=ON;")

    con.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "email TEXT UNIQUE,"
        "password TEXT,"
        "role TEXT DEFAULT 'user',"
        "email_verified INTEGER NOT NULL DEFAULT 0,"
        "plan TEXT,"
        "expires TEXT,"
        "created_at TEXT NOT NULL,"
        "updated_at TEXT NOT NULL,"
        "stripe_customer_id TEXT,"
        "stripe_subscription_id TEXT,"
        "stripe_status TEXT,"
        "stripe_current_period_end TEXT"
        ")"
    )

    # Lightweight migration for existing installs (SQLite) - idempotent
    for stmt in [
        "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'",
        "ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE users ADD COLUMN created_at TEXT",
        "ALTER TABLE users ADD COLUMN updated_at TEXT",
        "ALTER TABLE users ADD COLUMN stripe_customer_id TEXT",
        "ALTER TABLE users ADD COLUMN stripe_subscription_id TEXT",
        "ALTER TABLE users ADD COLUMN stripe_status TEXT",
        "ALTER TABLE users ADD COLUMN stripe_current_period_end TEXT",
    ]:
        try:
            con.execute(stmt)
        except Exception:
            pass

    # Backfill timestamps if null
    try:
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con.execute(
            "UPDATE users SET created_at=COALESCE(created_at, ?), updated_at=COALESCE(updated_at, ?)",
            (now, now),
        )
    except Exception:
        pass

    # Email verification tokens (Phase 4.1)
    con.execute(
        "CREATE TABLE IF NOT EXISTS email_verifications ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "user_email TEXT NOT NULL,"
        "token_hash TEXT NOT NULL,"
        "expires_at TEXT NOT NULL,"
        "used INTEGER NOT NULL DEFAULT 0,"
        "created_at TEXT NOT NULL"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_email_verifications_hash ON email_verifications(token_hash)")

    # Audit log (Phase 4.1)
    con.execute(
        "CREATE TABLE IF NOT EXISTS audit_log ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "actor_email TEXT,"
        "action TEXT NOT NULL,"
        "target_email TEXT,"
        "ip TEXT,"
        "meta TEXT,"
        "created_at TEXT NOT NULL"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at)")

    # API key storage (Phase 2.3)
    con.execute(
        "CREATE TABLE IF NOT EXISTS api_credentials ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "user_email TEXT NOT NULL,"
        "exchange TEXT NOT NULL,"
        "api_key_enc TEXT NOT NULL,"
        "api_secret_enc TEXT NOT NULL,"
        "created_at TEXT NOT NULL,"
        "updated_at TEXT NOT NULL,"
        "validated_at TEXT,"
        "validation_status TEXT,"
        "UNIQUE(user_email, exchange)"
        ")"
    )

    # Signals (Phase 4.3)
    con.execute(
        "CREATE TABLE IF NOT EXISTS signals ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "title TEXT NOT NULL,"
        "body TEXT NOT NULL,"
        "exchange TEXT,"
        "symbol TEXT,"
        "direction TEXT,"
        "timeframe TEXT,"
        "confidence INTEGER,"
        "status TEXT NOT NULL DEFAULT 'draft',"
        "created_by TEXT,"
        "created_at TEXT NOT NULL,"
        "updated_at TEXT NOT NULL,"
        "published_at TEXT,"
        "tags TEXT"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_signals_status_published ON signals(status, published_at)")

    # Signals migration (Phase 4.4)
    try:
        con.execute("ALTER TABLE signals ADD COLUMN tags TEXT")
    except Exception:
        pass


    con.execute(
        "CREATE TABLE IF NOT EXISTS signal_reads ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "signal_id INTEGER NOT NULL,"
        "user_email TEXT NOT NULL,"
        "read_at TEXT NOT NULL,"
        "UNIQUE(signal_id, user_email),"
        "FOREIGN KEY(signal_id) REFERENCES signals(id) ON DELETE CASCADE"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_signal_reads_user ON signal_reads(user_email)")

    # Notifications (Phase 4.3.1)
    con.execute(
        "CREATE TABLE IF NOT EXISTS notification_prefs ("
        "user_email TEXT PRIMARY KEY,"
        "email_enabled INTEGER NOT NULL DEFAULT 1,"
        "created_at TEXT NOT NULL,"
        "updated_at TEXT NOT NULL"
        ")"
    )

    con.execute(
        "CREATE TABLE IF NOT EXISTS signal_notifications ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "signal_id INTEGER NOT NULL,"
        "user_email TEXT NOT NULL,"
        "channel TEXT NOT NULL,"  # email
        "status TEXT NOT NULL,"   # sent|failed
        "sent_at TEXT NOT NULL,"
        "error TEXT,"
        "UNIQUE(signal_id, user_email, channel),"
        "FOREIGN KEY(signal_id) REFERENCES signals(id) ON DELETE CASCADE"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_signal_notifications_user ON signal_notifications(user_email)")

    
    # Telegram Notifications (Phase 4.3.2)
    con.execute(
        "CREATE TABLE IF NOT EXISTS telegram_prefs ("
        "user_email TEXT PRIMARY KEY,"
        "chat_id TEXT NOT NULL,"
        "enabled INTEGER NOT NULL DEFAULT 1,"
        "created_at TEXT NOT NULL,"
        "updated_at TEXT NOT NULL"
        ")"
    )

# Password reset tokens (Phase 2.4)
    con.execute(
        "CREATE TABLE IF NOT EXISTS password_resets ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "user_email TEXT NOT NULL,"
        "token_hash TEXT NOT NULL,"
        "expires_at TEXT NOT NULL,"
        "used INTEGER NOT NULL DEFAULT 0,"
        "created_at TEXT NOT NULL"
        ")"
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_password_resets_hash ON password_resets(token_hash)")
    # Rate limiting (Phase 4.5) - SQLite fallback (idempotent)
    con.execute(
        "CREATE TABLE IF NOT EXISTS rate_limit_counters ("
        "k TEXT PRIMARY KEY,"
        "window_start INTEGER NOT NULL,"
        "count INTEGER NOT NULL"
        ")"
    )



    con.commit()
    return con

def ensure_admin():
    con = db()
    row = con.execute("SELECT COUNT(*) FROM users").fetchone()
    count = int(row[0]) if row else 0
    if count == 0:
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con.execute(
            "INSERT INTO users (email,password,role,email_verified,plan,expires,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (
                ADMIN_EMAIL,
                generate_password_hash(ADMIN_PASSWORD),
                "admin",
                1,
                "admin",
                (datetime.utcnow() + timedelta(days=3650)).strftime("%Y-%m-%d"),
                now,
                now,
            ),
        )
        con.commit()
        print("[TEMTO] Auto-Admin created:", ADMIN_EMAIL)
        print("[TEMTO] Auto-Admin password:", ADMIN_PASSWORD)
        print("[TEMTO] Change via env TEMTO_ADMIN_EMAIL / TEMTO_ADMIN_PASSWORD")
    con.close()

def parse_date_yyyy_mm_dd(s: str):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None


def is_expired(expires_str: str) -> bool:
    if not expires_str:
        return True
    d = parse_date_yyyy_mm_dd(expires_str)
    if d is None:
        return True
    return datetime.utcnow().date() > d

def signal_limit_for_user(u):
    # Admin/support/pro: unlimited. Free: limit.
    if not u:
        return 0
    if u.get("is_admin") or u.get("is_support"):
        return 0
    if (u.get("plan") or "free") == "pro":
        return 0
    return max(1, int(SIGNALS_FREE_LIMIT))

def normalize_tags(raw: str):
    if not raw:
        return ""
    parts = [p.strip().lower() for p in raw.split(",")]
    parts = [p for p in parts if p]
    seen = set()
    out = []
    for p in parts:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return ",".join(out)

def tags_match_sql(tag: str):
    t = (tag or "").strip().lower()
    if not t:
        return None
    return (t, f"{t},%", f"%,{t},%", f"%,{t}")


def current_user():
    if "user" not in session:
        return None
    return {
        "email": session.get("user", ""),
        "plan": session.get("plan", "free"),
        "expires": session.get("expires", ""),
        "role": session.get("role", "user"),
        "email_verified": bool(session.get("email_verified", 0)),
        "is_admin": session.get("role", "user") == "admin",
        "is_support": session.get("role", "user") in ("support", "admin"),
    }


def require_login():
    ensure_admin()
    u = current_user()
    if not u:
        return False, redirect(url_for("login"))
    if TEMTO_REQUIRE_EMAIL_VERIFY and (not u["is_admin"]) and (not u["email_verified"]):
        return False, make_response(render_template("denied.html", message="Bitte verifiziere zuerst deine E-Mail. Prüfe dein Postfach."), 403)
    if not u["is_admin"] and is_expired(u["expires"]):
        return False, make_response(render_template("denied.html", message="Dein Abo ist abgelaufen. Bitte erneuere dein Abo."), 403)
    return True, u


def plan_limits(plan: str, is_admin: bool):
    if is_admin:
        return PLAN_LIMITS["admin"]
    return PLAN_LIMITS.get(plan or "free", PLAN_LIMITS["free"])


# ---------------------------
# Credential encryption helpers
# ---------------------------
def _derive_fernet_key(secret: str) -> bytes:
    # Fernet expects 32 urlsafe-base64 bytes
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_text(plaintext: str) -> str:
    plaintext = plaintext or ""
    if not TEMTO_CRED_SECRET:
        # Weak fallback: base64 (obfuscation only)
        return "b64:" + base64.b64encode(plaintext.encode("utf-8")).decode("utf-8")
    try:
        from cryptography.fernet import Fernet
        f = Fernet(_derive_fernet_key(TEMTO_CRED_SECRET))
        return "fernet:" + f.encrypt(plaintext.encode("utf-8")).decode("utf-8")
    except Exception:
        return "b64:" + base64.b64encode(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_text(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    if ciphertext.startswith("fernet:") and TEMTO_CRED_SECRET:
        try:
            from cryptography.fernet import Fernet
            f = Fernet(_derive_fernet_key(TEMTO_CRED_SECRET))
            return f.decrypt(ciphertext[len("fernet:"):].encode("utf-8")).decode("utf-8")
        except Exception:
            return ""
    if ciphertext.startswith("b64:"):
        try:
            return base64.b64decode(ciphertext[len("b64:"):].encode("utf-8")).decode("utf-8")
        except Exception:
            return ""
    return ""
def _smtp_send(to_email: str, subject: str, body: str):
    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        return False, "SMTP_HOST not set"
    port = int(os.environ.get("SMTP_PORT", "587") or "587")
    user = os.environ.get("SMTP_USER", "").strip()
    pwd = os.environ.get("SMTP_PASS", "").strip()
    from_email = os.environ.get("SMTP_FROM", "no-reply@temto.local").strip()

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=15) as s:
        s.ehlo()
        if port != 25:
            try:
                s.starttls()
                s.ehlo()
            except Exception:
                pass
        if user:
            s.login(user, pwd)
        s.send_message(msg)
    return True, ""

def app_base_url():
    return os.environ.get("APP_BASE_URL", "http://127.0.0.1:8080").strip().rstrip("/")


# Stripe URL defaults (Phase 4.2) – computed after app_base_url exists
if not STRIPE_SUCCESS_URL:
    STRIPE_SUCCESS_URL = app_base_url() + "/billing?success=1"
if not STRIPE_CANCEL_URL:
    STRIPE_CANCEL_URL = app_base_url() + "/billing?canceled=1"

def create_password_reset(email: str):
    # Returns raw token (to be sent), stores only hash in DB
    raw = secrets.token_hex(32)  # 64 chars
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    expires_at = (datetime.utcnow() + timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    con = db()
    con.execute(
        "INSERT INTO password_resets (user_email, token_hash, expires_at, used, created_at) VALUES (?,?,?,?,?)",
        (email, token_hash, expires_at, 0, now),
    )
    con.commit()
    con.close()
    return raw, expires_at

def consume_password_reset(raw_token: str):
    token_hash = hashlib.sha256((raw_token or "").encode("utf-8")).hexdigest()
    con = db()
    row = con.execute(
        "SELECT id, user_email, expires_at, used FROM password_resets WHERE token_hash=? ORDER BY id DESC LIMIT 1",
        (token_hash,),
    ).fetchone()
    if not row:
        con.close()
        return None, "Token ungültig."
    rid, user_email, expires_at, used = row
    try:
        exp_dt = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
    except Exception:
        con.close()
        return None, "Token ungültig."
    if used:
        con.close()
        return None, "Token wurde bereits verwendet."
    if datetime.utcnow() > exp_dt:
        con.close()
        return None, "Token ist abgelaufen."
    # mark used
    con.execute("UPDATE password_resets SET used=1 WHERE id=?", (rid,))
    con.commit()
    con.close()
    return user_email, ""




def credential_status(user_email: str, exchange: str = "pionex"):
    con = db()
    row = con.execute(
        "SELECT api_key_enc, api_secret_enc, updated_at, validated_at, validation_status "
        "FROM api_credentials WHERE user_email=? AND exchange=?",
        (user_email, exchange),
    ).fetchone()
    con.close()
    if not row:
        return {"saved": False, "updated_at": None, "validated_at": None, "validation_status": "not_configured"}
    return {
        "saved": True,
        "updated_at": row[2],
        "validated_at": row[3],
        "validation_status": row[4] or "not_validated",
    }


def validate_pionex_locally(api_key: str, api_secret: str) -> (bool, str):
    # We DO NOT trade. This is only a local format check (no network).
    api_key = (api_key or "").strip()
    api_secret = (api_secret or "").strip()
    if len(api_key) < 10:
        return False, "API Key zu kurz."
    if len(api_secret) < 10:
        return False, "API Secret zu kurz."
    return True, "Gespeichert (Format OK). Hinweis: Keine Online-Validierung in Phase 2.3."


def get_ip():
    return (request.headers.get("X-Forwarded-For", "") or request.remote_addr or "unknown").split(",")[0].strip()

def get_client_ip():
    behind = os.environ.get("TEMTO_BEHIND_PROXY", "0").strip() == "1"
    if behind:
        xff = request.headers.get("X-Forwarded-For", "").strip()
        if xff:
            return xff.split(",")[0].strip()
    return request.remote_addr or "0.0.0.0"

def _rl_key(name: str, ip: str):
    now = int(datetime.utcnow().timestamp())
    window = (now // RATE_LIMIT_WINDOW_SEC) * RATE_LIMIT_WINDOW_SEC
    return f"rl:{name}:{ip}:{window}", window

def rl_allow(name: str, ip: str, limit: int):
    if not RATE_LIMIT_ENABLED or limit <= 0:
        return True, None
    k, window = _rl_key(name, ip)

    if REDIS_URL:
        try:
            import redis as _redis
            r = _redis.Redis.from_url(REDIS_URL)
            n = r.incr(k)
            if n == 1:
                r.expire(k, RATE_LIMIT_WINDOW_SEC + 5)
            if n > limit:
                retry = window + RATE_LIMIT_WINDOW_SEC
                return False, retry
            return True, None
        except Exception:
            pass

    con = db()
    row = con.execute("SELECT window_start, count FROM rate_limit_counters WHERE k=?", (k,)).fetchone()
    if not row:
        con.execute("INSERT OR REPLACE INTO rate_limit_counters (k, window_start, count) VALUES (?,?,?)", (k, window, 1))
        con.commit()
        con.close()
        return True, None

    window_start, cnt = int(row[0]), int(row[1])
    if window_start != window:
        con.execute("UPDATE rate_limit_counters SET window_start=?, count=? WHERE k=?", (window, 1, k))
        con.commit()
        con.close()
        return True, None

    cnt += 1
    con.execute("UPDATE rate_limit_counters SET count=? WHERE k=?", (cnt, k))
    con.commit()
    con.close()
    if cnt > limit:
        retry = window + RATE_LIMIT_WINDOW_SEC
        return False, retry
    return True, None

def rate_limit_or_429(name: str, limit: int):
    ip = get_client_ip()
    ok, retry_at = rl_allow(name, ip, limit)
    if ok:
        return None
    retry_after = max(1, int(retry_at - int(datetime.utcnow().timestamp())))
    resp = make_response("Too Many Requests", 429)
    resp.headers["Retry-After"] = str(retry_after)
    return resp

def audit(actor_email: str, action: str, target_email: str = None, meta: str = None):
    try:
        con = db()
        con.execute(
            "INSERT INTO audit_log (actor_email, action, target_email, ip, meta, created_at) VALUES (?,?,?,?,?,?)",
            (actor_email, action, target_email, get_ip(), meta, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")),
        )
        con.commit()
        con.close()
    except Exception:
        pass

def create_email_verification(email: str):
    raw = secrets.token_hex(32)
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    expires_at = (datetime.utcnow() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    con = db()
    con.execute(
        "INSERT INTO email_verifications (user_email, token_hash, expires_at, used, created_at) VALUES (?,?,?,?,?)",
        (email, token_hash, expires_at, 0, now),
    )
    con.commit()
    con.close()
    return raw, expires_at

def consume_email_verification(raw_token: str):
    token_hash = hashlib.sha256((raw_token or "").encode("utf-8")).hexdigest()
    con = db()
    row = con.execute(
        "SELECT id, user_email, expires_at, used FROM email_verifications WHERE token_hash=? ORDER BY id DESC LIMIT 1",
        (token_hash,),
    ).fetchone()
    if not row:
        con.close()
        return None, "Token ungültig."
    rid, user_email, expires_at, used = row
    try:
        exp_dt = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
    except Exception:
        con.close()
        return None, "Token ungültig."
    if used:
        con.close()
        return None, "Token wurde bereits verwendet."
    if datetime.utcnow() > exp_dt:
        con.close()
        return None, "Token ist abgelaufen."
    con.execute("UPDATE email_verifications SET used=1 WHERE id=?", (rid,))
    con.commit()
    con.close()
    return user_email, ""

def send_verify_email(email: str, link: str):
    subject = "TEMTO E-Mail verifizieren"
    body = f"Bitte verifiziere deine E-Mail für TEMTO.\n\nLink (gültig 24h):\n{link}\n\nWenn du dich nicht registriert hast, ignoriere diese Nachricht."
    sent, reason = _smtp_send(email, subject, body)
    if not sent:
        print("[TEMTO] Email verification link (dev):", {"to": email, "link": link, "reason": reason})

def ensure_stripe_customer(email: str):
    if not stripe_enabled():
        return None
    con = db()
    row = con.execute("SELECT stripe_customer_id FROM users WHERE email=?", (email,)).fetchone()
    cust_id = row[0] if row else None
    if cust_id:
        con.close()
        return cust_id
    # create customer
    cust = stripe.Customer.create(email=email, metadata={"product": "TEMTO"})
    cust_id = cust["id"]
    con.execute("UPDATE users SET stripe_customer_id=?, updated_at=? WHERE email=?",
                (cust_id, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), email))
    con.commit()
    con.close()
    return cust_id

def upsert_subscription_from_stripe(email: str, subscription):
    # subscription can be dict or stripe object
    sub_id = subscription.get("id") if isinstance(subscription, dict) else subscription.id
    status = subscription.get("status") if isinstance(subscription, dict) else subscription.status
    cpe = subscription.get("current_period_end") if isinstance(subscription, dict) else subscription.current_period_end
    # store as ISO-ish string
    cpe_str = ""
    if cpe:
        try:
            cpe_str = datetime.utcfromtimestamp(int(cpe)).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            cpe_str = str(cpe)
    # Map to TEMTO plan: active/trialing => pro else free
    plan = "pro" if status in ("active","trialing") else "free"
    expires = cpe_str[:10] if cpe_str else ""
    con = db()
    con.execute(
        "UPDATE users SET plan=?, expires=?, stripe_subscription_id=?, stripe_status=?, stripe_current_period_end=?, updated_at=? WHERE email=?",
        (plan, expires, sub_id, status, cpe_str, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), email),
    )
    con.commit()
    con.close()
    return plan, status

def get_notification_pref(email: str):
    con = db()
    row = con.execute("SELECT email_enabled FROM notification_prefs WHERE user_email=?", (email,)).fetchone()
    if not row:
        # default enabled
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        try:
            con.execute(
                "INSERT INTO notification_prefs (user_email,email_enabled,created_at,updated_at) VALUES (?,?,?,?)",
                (email, 1, now, now),
            )
            con.commit()
        except Exception:
            pass
        con.close()
        return True
    con.close()
    return bool(int(row[0] or 0))

def set_notification_pref(email: str, email_enabled: bool):
    con = db()
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    try:
        con.execute(
            "INSERT INTO notification_prefs (user_email,email_enabled,created_at,updated_at) VALUES (?,?,?,?) "
            "ON CONFLICT(user_email) DO UPDATE SET email_enabled=excluded.email_enabled, updated_at=excluded.updated_at",
            (email, 1 if email_enabled else 0, now, now),
        )
        con.commit()
    except Exception:
        # fallback for older sqlite builds without ON CONFLICT DO UPDATE
        try:
            con.execute("UPDATE notification_prefs SET email_enabled=?, updated_at=? WHERE user_email=?", (1 if email_enabled else 0, now, email))
            con.commit()
        except Exception:
            pass
    con.close()

def send_signal_email(to_email: str, signal_id: int, title: str):
    link = f"{app_base_url()}/signals/{signal_id}"
    subject = f"TEMTO Signal: {title}"
    body = (
        f"Neues TEMTO Signal wurde veröffentlicht.\n\n"
        f"Titel: {title}\n"
        f"Link: {link}\n\n"
        f"Disclaimer: TEMTO liefert nur Signale. Keine Anlageberatung. Keine Auto-Ausführung.\n"
    )
    sent, reason = _smtp_send(to_email, subject, body)
    if not sent:
        print("[TEMTO] Signal email (dev fallback):", {"to": to_email, "signal_id": signal_id, "link": link, "reason": reason})
    return sent, reason

def notify_published_signal(signal_id: int, title: str, actor_email: str = None):
    if not NOTIFY_EMAIL_ON_SIGNAL:
        return
    # Notify verified users with email_enabled preference.
    con = db()
    users = con.execute(
        "SELECT email FROM users WHERE email_verified=1 AND role IN ('user','support','admin')"
    ).fetchall()
    con.close()

    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    for (email,) in users:
        # respect preference
        try:
            if not get_notification_pref(email):
                continue
        except Exception:
            pass

        # idempotency: insert unique record first
        con2 = db()
        try:
            con2.execute(
                "INSERT OR IGNORE INTO signal_notifications (signal_id,user_email,channel,status,sent_at,error) VALUES (?,?,?,?,?,?)",
                (signal_id, email, "email", "sent", now, ""),
            )
            con2.commit()
            # check if row exists (means not ignored). We can detect by querying.
            row = con2.execute(
                "SELECT status FROM signal_notifications WHERE signal_id=? AND user_email=? AND channel='email'",
                (signal_id, email),
            ).fetchone()
            con2.close()
            if not row:
                continue
        except Exception:
            con2.close()
            continue

        sent, reason = send_signal_email(email, signal_id, title)
        con3 = db()
        try:
            con3.execute(
                "UPDATE signal_notifications SET status=?, error=?, sent_at=? WHERE signal_id=? AND user_email=? AND channel='email'",
                ("sent" if sent else "failed", "" if sent else (reason or "send_failed"), now, signal_id, email),
            )
            con3.commit()
            con3.close()
        except Exception:
            con3.close()
        if actor_email:
            audit(actor_email, "signal_notification_attempt", meta=f"signal_id={signal_id},to={email},sent={sent}")




@app.route("/login", methods=["GET", "POST"])
def login():
    ensure_admin()
    if request.method == "POST":
        ip = get_ip()
        ok_rl, retry = rate_limit(f"login:{ip}", 20, 15 * 60)
        if not ok_rl:
            flash("Zu viele Login-Versuche. Bitte später erneut versuchen.")
            audit(None, "login_rate_limited", meta=f"ip={ip}")
            return render_template("login.html", admin_email=ADMIN_EMAIL, open_registration=TEMTO_OPEN_REGISTRATION), 429

        con = db()
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        cur = con.execute("SELECT email,password,role,email_verified,plan,expires FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        con.close()

        if row and check_password_hash(row[1], password):
            session["user"] = row[0]
            session["role"] = (row[2] or "user")
            session["email_verified"] = int(row[3] or 0)
            session["plan"] = row[4] or "free"
            session["expires"] = row[5] or ""
            audit(row[0], "login_success")
            return redirect(url_for("index"))

        audit(email or None, "login_failed")
        flash("Login fehlgeschlagen (E-Mail/Passwort prüfen).", "fail")

    return render_template("login.html", admin_email=ADMIN_EMAIL, open_registration=TEMTO_OPEN_REGISTRATION)



@app.route("/register", methods=["GET", "POST"])
def register():
    ensure_admin()
    if not TEMTO_OPEN_REGISTRATION:
        flash("Registrierung ist deaktiviert.", "fail")
        return redirect(url_for("login"))

    if request.method == "POST":
        ip = get_ip()
        ok_rl, retry = rate_limit(f"register:{ip}", 10, 60 * 60)
        if not ok_rl:
            flash("Zu viele Anfragen. Bitte später erneut versuchen.", "fail")
            return render_template("register.html"), 429

        email = request.form.get("email", "").lower().strip()
        pw1 = request.form.get("password", "")
        pw2 = request.form.get("password2", "")
        if not email or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Bitte eine gültige E-Mail eingeben.", "fail")
            return render_template("register.html"), 400
        if pw1 != pw2:
            flash("Passwörter stimmen nicht überein.", "fail")
            return render_template("register.html"), 400
        ok_pw, reason = password_policy(pw1)
        if not ok_pw:
            flash(reason, "fail")
            return render_template("register.html"), 400

        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con = db()
        exists = con.execute("SELECT email FROM users WHERE email=?", (email,)).fetchone()
        if exists:
            con.close()
            flash("Wenn ein Konto existiert, sende wir eine Verifikationsmail (falls nötig).", "ok")
            # Do not reveal existence; allow resend
            raw, _ = create_email_verification(email)
            link = f"{app_base_url()}/verify-email?token={raw}"
            send_verify_email(email, link)
            audit(email, "register_resend_verification")
            return redirect(url_for("login"))

        con.execute(
            "INSERT INTO users (email,password,role,email_verified,plan,expires,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (email, generate_password_hash(pw1), "user", 0, "free", "", now, now),
        )
        con.commit()
        con.close()

        raw, _ = create_email_verification(email)
        link = f"{app_base_url()}/verify-email?token={raw}"
        send_verify_email(email, link)
        audit(email, "register_created")

        flash("Account erstellt. Bitte verifiziere deine E-Mail (Link im Postfach).", "ok")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/verify-email")
def verify_email():
    ensure_admin()
    token = request.args.get("token", "").strip()
    if not token:
        flash("Token fehlt.", "fail")
        return redirect(url_for("login"))

    email, err = consume_email_verification(token)
    if not email:
        flash(err or "Token ungültig oder abgelaufen.", "fail")
        return redirect(url_for("login"))

    con = db()
    con.execute("UPDATE users SET email_verified=1, updated_at=? WHERE email=?", (datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), email))
    con.commit()
    con.close()
    audit(email, "email_verified")

    flash("E-Mail verifiziert. Du kannst dich jetzt einloggen.", "ok")
    return redirect(url_for("login"))

@app.post("/resend-verification")
def resend_verification():
    ensure_admin()
    if not TEMTO_OPEN_REGISTRATION:
        return redirect(url_for("login"))
    email = request.form.get("email", "").lower().strip()
    # Always generic
    flash("Wenn ein Konto existiert, wurde ein Verifikationslink gesendet.", "ok")
    if email and re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        con = db()
        row = con.execute("SELECT email, email_verified FROM users WHERE email=?", (email,)).fetchone()
        con.close()
        if row and int(row[1] or 0) == 0:
            raw, _ = create_email_verification(email)
            link = f"{app_base_url()}/verify-email?token={raw}"
            send_verify_email(email, link)
            audit(email, "email_verification_resent")
    return redirect(url_for("login"))

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    ensure_admin()
    # Rate-limit by IP (anti-spam)
    ip = (request.headers.get("X-Forwarded-For", "") or request.remote_addr or "unknown").split(",")[0].strip()
    if request.method == "POST":
        ok_rl, retry = rate_limit(f"fp:{ip}", 5, 60 * 60)
        if not ok_rl:
            flash("Zu viele Anfragen. Bitte später erneut versuchen.")
            return render_template("forgot_password.html"), 429

        email = request.form.get("email", "").lower().strip()
        # Generic response (anti-enumeration)
        flash("Wenn ein Konto existiert, wurde ein Reset-Link gesendet.", "ok")
        audit(None, "password_reset_requested", meta=f"ip={ip}")

        # Only proceed if email is syntactically OK
        if email and re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            con = db()
            row = con.execute("SELECT email FROM users WHERE email=?", (email,)).fetchone()
            con.close()
            if row:
                raw, _expires_at = create_password_reset(email)
                link = f"{app_base_url()}/reset-password?token={raw}"
                subject = "TEMTO Passwort zurücksetzen"
                body = f"Du hast ein Zurücksetzen deines TEMTO-Passworts angefordert.\n\nLink (gültig für kurze Zeit):\n{link}\n\nWenn du das nicht warst, ignoriere diese Nachricht."
                sent, reason = _smtp_send(email, subject, body)
                if not sent:
                    # Dev fallback
                    print("[TEMTO] Password reset link (dev):", {"to": email, "link": link, "reason": reason})
        return redirect(url_for("forgot_password"))

    return render_template("forgot_password.html")

@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    ensure_admin()
    raw_token = request.args.get("token", "").strip()

    if request.method == "POST":
        ip = (request.headers.get("X-Forwarded-For", "") or request.remote_addr or "unknown").split(",")[0].strip()
        ok_rl, retry = rate_limit(f"rp:{ip}", 10, 60 * 60)
        if not ok_rl:
            flash("Zu viele Anfragen. Bitte später erneut versuchen.")
            return render_template("reset_password.html", token=raw_token), 429

        token = request.form.get("token", "").strip()
        pw1 = request.form.get("password", "")
        pw2 = request.form.get("password2", "")
        if not token:
            flash("Token fehlt.", "fail")
            return render_template("reset_password.html", token=raw_token), 400
        if pw1 != pw2:
            flash("Passwörter stimmen nicht überein.", "fail")
            return render_template("reset_password.html", token=token), 400

        ok_pw, reason = password_policy(pw1)
        if not ok_pw:
            flash(reason, "fail")
            return render_template("reset_password.html", token=token), 400

        user_email, err = consume_password_reset(token)
        if not user_email:
            flash(err or "Token ungültig oder abgelaufen.", "fail")
            return render_template("reset_password.html", token=token), 400

        con = db()
        con.execute("UPDATE users SET password=? WHERE email=?", (generate_password_hash(pw1), user_email))
        con.commit()
        con.close()

        audit(user_email, "password_reset_completed")
        flash("Passwort aktualisiert. Du kannst dich jetzt einloggen.", "ok")
        return redirect(url_for("login"))

    return render_template("reset_password.html", token=raw_token)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    limits = plan_limits(u["plan"], u["is_admin"])
    cred = credential_status(u["email"], "pionex")
    security_level = "strong" if TEMTO_CRED_SECRET else "weak"
    return render_template(
        "index.html",
        user=u["email"],
        plan=u["plan"],
        expires=u["expires"],
        limits=limits,
        is_admin=u["is_admin"],
        is_support=u["is_support"],
        role=u["role"],
        email_verified=u["email_verified"],
        cred=cred,
        security_level=security_level,
    )


@app.route("/settings/api", methods=["GET", "POST"])
def settings_api():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    exchange = "pionex"
    status = credential_status(u["email"], exchange)
    security_level = "strong" if TEMTO_CRED_SECRET else "weak"

    if request.method == "POST":
        api_key = request.form.get("api_key", "").strip()
        api_secret = request.form.get("api_secret", "").strip()

        # Save encrypted
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con = db()
        try:
            con.execute(
                "INSERT INTO api_credentials (user_email,exchange,api_key_enc,api_secret_enc,created_at,updated_at,validated_at,validation_status) "
                "VALUES (?,?,?,?,?,?,?,?) "
                "ON CONFLICT(user_email,exchange) DO UPDATE SET api_key_enc=excluded.api_key_enc, api_secret_enc=excluded.api_secret_enc, updated_at=excluded.updated_at, validation_status=excluded.validation_status",
                (
                    u["email"],
                    exchange,
                    encrypt_text(api_key),
                    encrypt_text(api_secret),
                    now,
                    now,
                    None,
                    "not_validated",
                ),
            )
            con.commit()
        finally:
            con.close()

        flash("API-Daten gespeichert.", "ok")
        audit(u["email"], "api_credentials_saved")
        status = credential_status(u["email"], exchange)

    # We never show secrets back
    return render_template(
        "settings_api.html",
        user=u["email"],
        plan=u["plan"],
        expires=u["expires"],
        limits=plan_limits(u["plan"], u["is_admin"]),
        is_admin=u["is_admin"],
        is_support=u["is_support"],
        role=u["role"],
        email_verified=u["email_verified"],
        status=status,
        security_level=security_level,
        cred_secret_set=bool(TEMTO_CRED_SECRET),
    )



@app.post("/settings/api/delete")
def settings_api_delete():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    exchange = "pionex"
    con = db()
    con.execute("DELETE FROM api_credentials WHERE user_email=? AND exchange=?", (u["email"], exchange))
    con.commit()
    con.close()
    flash("API-Daten gelöscht.", "ok")
    audit(u["email"], "api_credentials_deleted")
    return redirect(url_for("settings_api"))

@app.post("/settings/api/validate")
def settings_api_validate():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    exchange = "pionex"

    con = db()
    row = con.execute(
        "SELECT api_key_enc, api_secret_enc FROM api_credentials WHERE user_email=? AND exchange=?",
        (u["email"], exchange),
    ).fetchone()
    if not row:
        con.close()
        flash("Keine API-Daten gefunden. Bitte zuerst speichern.", "fail")
        return redirect(url_for("settings_api"))

    api_key = decrypt_text(row[0])
    api_secret = decrypt_text(row[1])
    ok2, msg = validate_pionex_locally(api_key, api_secret)

    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    con.execute(
        "UPDATE api_credentials SET validated_at=?, validation_status=? WHERE user_email=? AND exchange=?",
        (now, "valid" if ok2 else "invalid", u["email"], exchange),
    )
    con.commit()
    con.close()

    flash(msg, "ok" if ok2 else "fail")
    return redirect(url_for("settings_api"))


@app.route("/billing")
def billing():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    con = db()
    row = con.execute(
        "SELECT plan, expires, stripe_customer_id, stripe_subscription_id, stripe_status, stripe_current_period_end, email_verified, role "
        "FROM users WHERE email=?",
        (u["email"],),
    ).fetchone()
    con.close()
    plan, expires, cust_id, sub_id, status, cpe, verified, role = row if row else (u["plan"], u["expires"], None, None, None, None, 0, u["role"])
    return render_template(
        "billing.html",
        plan=plan,
        expires=expires,
        stripe_enabled=stripe_enabled(),
        sub_id=sub_id,
        status=status,
        cpe=cpe,
        email=u["email"],
    )

@app.post("/billing/checkout")
def billing_checkout():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    if not stripe_enabled():
        flash("Stripe ist nicht konfiguriert.", "fail")
        return redirect(url_for("billing"))
    price = request.form.get("price", "pro_monthly")
    price_id = STRIPE_PRICE_PRO if price == "pro_monthly" else STRIPE_PRICE_PRO_YEARLY
    if not price_id:
        flash("Preis-ID fehlt (ENV STRIPE_PRICE_*).", "fail")
        return redirect(url_for("billing"))

    cust_id = ensure_stripe_customer(u["email"])
    session_obj = stripe.checkout.Session.create(
        mode="subscription",
        customer=cust_id,
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=STRIPE_SUCCESS_URL,
        cancel_url=STRIPE_CANCEL_URL,
        client_reference_id=u["email"],
        metadata={"email": u["email"]},
    )
    audit(u["email"], "stripe_checkout_created", meta=f"session={session_obj.get('id')}")
    return redirect(session_obj.url)

@app.post("/billing/portal")
def billing_portal():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    if not (stripe is not None and STRIPE_SECRET_KEY):
        flash("Stripe ist nicht konfiguriert.", "fail")
        return redirect(url_for("billing"))
    cust_id = ensure_stripe_customer(u["email"])
    portal = stripe.billing_portal.Session.create(
        customer=cust_id,
        return_url=app_base_url() + "/billing",
    )
    audit(u["email"], "stripe_portal_opened")
    return redirect(portal.url)

@app.post("/stripe/webhook")
def stripe_webhook():
    # Stripe calls this endpoint; do NOT require login.
    if stripe is None or not STRIPE_WEBHOOK_SECRET:
        return "", 204
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except Exception as e:
        return "bad signature", 400

    etype = event.get("type")
    data_obj = event.get("data", {}).get("object", {})

    # Handle subscription lifecycle
    if etype in ("customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"):
        customer = data_obj.get("customer")
        # find email via customer metadata or lookup
        email = None
        try:
            cust = stripe.Customer.retrieve(customer)
            email = cust.get("email") or cust.get("metadata", {}).get("email")
        except Exception:
            pass
        # fallback: try DB mapping
        if not email:
            con = db()
            r = con.execute("SELECT email FROM users WHERE stripe_customer_id=?", (customer,)).fetchone()
            con.close()
            email = r[0] if r else None
        if email:
            plan, status = upsert_subscription_from_stripe(email, data_obj)
            audit(email, "stripe_subscription_event", meta=f"type={etype},status={status}")
    return "", 200

@app.get("/signals")
def signals():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    limit = signal_limit_for_user(u)

    q = (request.args.get("q") or "").strip()
    tag = (request.args.get("tag") or "").strip().lower()
    exchange = (request.args.get("exchange") or "").strip()
    symbol = (request.args.get("symbol") or "").strip()
    direction = (request.args.get("direction") or "").strip().lower()
    timeframe = (request.args.get("timeframe") or "").strip().lower()

    where = ["status='published'"]
    params = []

    if exchange:
        where.append("lower(coalesce(exchange,'')) = lower(?)")
        params.append(exchange)
    if symbol:
        where.append("lower(coalesce(symbol,'')) LIKE lower(?)")
        params.append("%" + symbol + "%")
    if direction in ("long", "short"):
        where.append("lower(coalesce(direction,'')) = ?")
        params.append(direction)
    if timeframe:
        where.append("lower(coalesce(timeframe,'')) = ?")
        params.append(timeframe)
    if tag:
        pats = tags_match_sql(tag)
        if pats:
            where.append("(tags = ? OR tags LIKE ? OR tags LIKE ? OR tags LIKE ?)")
            params.extend(list(pats))

    if q:
        where.append("(title LIKE ? OR body LIKE ? OR coalesce(symbol,'') LIKE ? OR coalesce(exchange,'') LIKE ?)")
        params.extend(["%" + q + "%", "%" + q + "%", "%" + q + "%", "%" + q + "%"])

    where_sql = " AND ".join(where)
    sql = (
        "SELECT id,title,exchange,symbol,direction,timeframe,confidence,published_at,tags "
        "FROM signals WHERE " + where_sql + " ORDER BY published_at DESC"
    )

    if limit and limit > 0:
        sql += " LIMIT ?"
        params.append(limit)

    con = db()
    rows = con.execute(sql, tuple(params)).fetchall()

    unread_ids = []
    if rows:
        ids = tuple([r[0] for r in rows])
        qmarks = ",".join(["?"] * len(ids))
        read = con.execute(
            f"SELECT signal_id FROM signal_reads WHERE user_email=? AND signal_id IN ({qmarks})",
            (u["email"], *ids),
        ).fetchall()
        read_set = set([r[0] for r in read])
        unread_ids = [sid for sid in ids if sid not in read_set]

    tag_rows = con.execute(
        "SELECT tags FROM signals WHERE status='published' ORDER BY published_at DESC LIMIT ?",
        (SIGNALS_SEARCH_MAX,),
    ).fetchall()
    con.close()

    tags = {}
    for (tstr,) in tag_rows:
        if not tstr:
            continue
        for t in tstr.split(","):
            t = (t or "").strip().lower()
            if not t:
                continue
            tags[t] = tags.get(t, 0) + 1
    top_tags = sorted(tags.items(), key=lambda kv: kv[1], reverse=True)[:20]

    return render_template(
        "signals.html",
        signals=rows,
        limit=limit,
        unread_ids=set(unread_ids),
        q=q,
        tag=tag,
        exchange=exchange,
        symbol=symbol,
        direction=direction,
        timeframe=timeframe,
        top_tags=top_tags,
    )


@app.get("/signals/<int:signal_id>")
def signal_detail(signal_id: int):
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj

    con = db()
    row = con.execute(
        "SELECT id,title,body,exchange,symbol,direction,timeframe,confidence,status,published_at,tags FROM signals WHERE id=?",
        (signal_id,),
    ).fetchone()
    if not row:
        con.close()
        return render_template("denied.html", message="Signal nicht gefunden."), 404
    if row[8] != "published" and (not u["is_support"]):
        con.close()
        return render_template("denied.html", message="Kein Zugriff auf dieses Signal."), 403

    # Mark read (best-effort) for published signals
    if row[8] == "published":
        try:
            con.execute(
                "INSERT OR IGNORE INTO signal_reads (signal_id,user_email,read_at) VALUES (?,?,?)",
                (signal_id, u["email"], datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")),
            )
            con.commit()
        except Exception:
            pass
    con.close()

    audit(u["email"], "signal_viewed", meta=f"signal_id={signal_id}")
    return render_template("signal_detail.html", s=row)

@app.route("/admin/signals", methods=["GET", "POST"])
def admin_signals():
    ensure_admin()
    u = current_user()
    if not u or not u["is_admin"]:
        flash("Admin-Zugriff: bitte mit Admin-Account einloggen.")
        return redirect(url_for("login"))

    con = db()
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    if request.method == "POST":
        action = request.form.get("action", "create")

        if action == "create":
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()
            exchange = request.form.get("exchange", "").strip()
            symbol = request.form.get("symbol", "").strip()
            direction = request.form.get("direction", "").strip()
            timeframe = request.form.get("timeframe", "").strip()
            confidence = int(request.form.get("confidence", "50") or "50")
            tags = normalize_tags(request.form.get("tags", ""))
            tags = normalize_tags(request.form.get("tags", ""))
            status = request.form.get("status", "draft").strip()

            if not title or not body:
                flash("Titel und Text sind Pflicht.", "fail")
            else:
                published_at = now if status == "published" else ""
                con.execute(
                    "INSERT INTO signals (title,body,exchange,symbol,direction,timeframe,confidence,status,created_by,created_at,updated_at,published_at,tags) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (title, body, exchange, symbol, direction, timeframe, confidence, status, u["email"], now, now, published_at, tags),
                )
                con.commit()
                audit(u["email"], "admin_signal_created", meta=f"status={status}")
                flash("Signal erstellt.", "ok")

        elif action == "update":
            sid = int(request.form.get("id", "0") or "0")
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()
            exchange = request.form.get("exchange", "").strip()
            symbol = request.form.get("symbol", "").strip()
            direction = request.form.get("direction", "").strip()
            timeframe = request.form.get("timeframe", "").strip()
            confidence = int(request.form.get("confidence", "50") or "50")
            status = request.form.get("status", "draft").strip()

            cur = con.execute("SELECT status,published_at FROM signals WHERE id=?", (sid,)).fetchone()
            if cur:
                old_status, old_pub = cur
                published_at = old_pub
                if old_status != "published" and status == "published":
                    published_at = now
                if status != "published":
                    published_at = ""
                con.execute(
                    "UPDATE signals SET title=?, body=?, exchange=?, symbol=?, direction=?, timeframe=?, confidence=?, status=?, updated_at=?, published_at=?, tags=? WHERE id=?",
                    (title, body, exchange, symbol, direction, timeframe, confidence, status, now, published_at, tags, sid),
                )
                con.commit()
                if old_status != "published" and status == "published":
                    notify_published_signal(sid, title, actor_email=u["email"])
                    notify_telegram_signal(sid, title)
                audit(u["email"], "admin_signal_updated", meta=f"id={sid},status={status}")
                flash("Signal aktualisiert.", "ok")

        elif action == "delete":
            sid = int(request.form.get("id", "0") or "0")
            con.execute("DELETE FROM signals WHERE id=?", (sid,))
            con.commit()
            audit(u["email"], "admin_signal_deleted", meta=f"id={sid}")
            flash("Signal gelöscht.", "ok")

    rows = con.execute(
        "SELECT id,title,status,exchange,symbol,direction,timeframe,confidence,created_at,published_at,updated_at,created_by,tags "
        "FROM signals ORDER BY id DESC"
    ).fetchall()
    con.close()
    return render_template("admin_signals.html", signals=rows)

@app.route("/admin", methods=["GET","POST"])
def admin():
    ensure_admin()
    u = current_user()
    if not u or not u["is_admin"]:
        flash("Admin-Zugriff: bitte mit Admin-Account einloggen.")
        return redirect(url_for("login"))

    con = db()

    if request.method == "POST":
        action = request.form.get("action", "create")
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        if action == "create":
            email = request.form.get("email", "").lower().strip()
            password = request.form.get("password", "").strip()
            role = request.form.get("role", "user").strip()
            verified = 1 if request.form.get("email_verified") == "1" else 0
            plan = request.form.get("plan", "free").strip()
            days = int(request.form.get("days", "30") or "30")
            expires = (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d") if plan != "admin" else (datetime.utcnow() + timedelta(days=3650)).strftime("%Y-%m-%d")

            if not email or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                flash("Ungültige E-Mail.", "fail")
            elif not password or len(password) < 6:
                flash("Passwort zu kurz (min. 6).", "fail")
            else:
                try:
                    con.execute(
                        "INSERT INTO users (email,password,role,email_verified,plan,expires,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
                        (email, generate_password_hash(password), role, verified, plan, expires, now, now),
                    )
                    con.commit()
                    audit(u["email"], "admin_create_user", target_email=email, meta=f"role={role},plan={plan}")
                    flash("Benutzer erstellt.", "ok")
                    if TEMTO_REQUIRE_EMAIL_VERIFY and verified == 0:
                        raw, _ = create_email_verification(email)
                        link = f"{app_base_url()}/verify-email?token={raw}"
                        send_verify_email(email, link)
                except Exception as e:
                    flash(f"Fehler: {e}", "fail")

        elif action == "update_subscription":
            email = request.form.get("email", "").lower().strip()
            plan = request.form.get("plan", "free").strip()
            days = int(request.form.get("days", "30") or "30")
            expires = (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d")
            try:
                con.execute("UPDATE users SET plan=?, expires=?, updated_at=? WHERE email=?", (plan, expires, now, email))
                con.commit()
                audit(u["email"], "admin_update_subscription", target_email=email, meta=f"plan={plan},days={days}")
                flash("Abo aktualisiert.", "ok")
            except Exception as e:
                flash(f"Fehler: {e}", "fail")

        elif action == "set_role":
            email = request.form.get("email", "").lower().strip()
            role = request.form.get("role", "user").strip()
            try:
                con.execute("UPDATE users SET role=?, updated_at=? WHERE email=?", (role, now, email))
                con.commit()
                audit(u["email"], "admin_set_role", target_email=email, meta=f"role={role}")
                flash("Rolle aktualisiert.", "ok")
            except Exception as e:
                flash(f"Fehler: {e}", "fail")

        elif action == "set_verified":
            email = request.form.get("email", "").lower().strip()
            verified = 1 if request.form.get("email_verified") == "1" else 0
            try:
                con.execute("UPDATE users SET email_verified=?, updated_at=? WHERE email=?", (verified, now, email))
                con.commit()
                audit(u["email"], "admin_set_verified", target_email=email, meta=f"verified={verified}")
                flash("Verifikationsstatus aktualisiert.", "ok")
            except Exception as e:
                flash(f"Fehler: {e}", "fail")

        elif action == "reset_password":
            email = request.form.get("email", "").lower().strip()
            password = request.form.get("password", "").strip()
            if not password or len(password) < 6:
                flash("Passwort zu kurz (min. 6).", "fail")
            else:
                try:
                    con.execute("UPDATE users SET password=?, updated_at=? WHERE email=?", (generate_password_hash(password), now, email))
                    con.commit()
                    audit(u["email"], "admin_reset_password", target_email=email)
                    flash("Passwort gesetzt.", "ok")
                except Exception as e:
                    flash(f"Fehler: {e}", "fail")

        elif action == "delete_user":
            email = request.form.get("email", "").lower().strip()
            if email == ADMIN_EMAIL:
                flash("Admin-Account kann nicht gelöscht werden.", "fail")
            else:
                try:
                    con.execute("DELETE FROM users WHERE email=?", (email,))
                    con.execute("DELETE FROM api_credentials WHERE user_email=?", (email,))
                    con.commit()
                    audit(u["email"], "admin_delete_user", target_email=email)
                    flash("Benutzer gelöscht.", "ok")
                except Exception as e:
                    flash(f"Fehler: {e}", "fail")

    users = con.execute("SELECT email,role,email_verified,plan,expires,created_at,updated_at FROM users ORDER BY email ASC").fetchall()
    con.close()
    return render_template("admin.html", users=users, admin_email=ADMIN_EMAIL, open_registration=TEMTO_OPEN_REGISTRATION)



@app.route("/admin/api-status")
def admin_api_status():
    ensure_admin()
    u = current_user()
    if not u or not u["is_admin"]:
        flash("Admin-Zugriff: bitte mit Admin-Account einloggen.")
        return redirect(url_for("login"))

    con = db()
    rows = con.execute(
        "SELECT u.email, u.plan, u.expires, a.updated_at, a.validated_at, a.validation_status "
        "FROM users u "
        "LEFT JOIN api_credentials a ON a.user_email=u.email AND a.exchange='pionex' "
        "ORDER BY u.email ASC"
    ).fetchall()
    con.close()

    users = []
    for r in rows:
        email, plan, expires, updated_at, validated_at, validation_status = r
        if updated_at is None:
            api_status = "not_configured"
        else:
            api_status = validation_status or "not_validated"
        users.append({
            "email": email,
            "plan": plan,
            "expires": expires,
            "api_status": api_status,
            "updated_at": updated_at,
            "validated_at": validated_at,
        })

    return render_template("admin_api_status.html", users=users, admin_email=ADMIN_EMAIL)


@app.route("/support/users")
def support_users():
    ensure_admin()
    u = current_user()
    if not u or not u["is_support"]:
        flash("Support-Zugriff: bitte mit Support/Admin einloggen.")
        return redirect(url_for("login"))

    con = db()
    users = con.execute(
        "SELECT email,role,email_verified,plan,expires,created_at,updated_at FROM users ORDER BY email ASC"
    ).fetchall()
    con.close()
    return render_template("support_users.html", users=users)


@app.post("/api/internal/signals")
@app.post("/internal/signals")
def api_internal_signals_create():
    # Bot -> WebApp: create a signal in TEMTO DB.
    if not INTERNAL_TOKEN:
        return jsonify({"ok": False, "error": "internal_token_not_configured"}), 500

    token = request.headers.get("X-TEMTO-TOKEN", "")
    if token != INTERNAL_TOKEN:
        return jsonify({"ok": False, "error": "unauthorized"}), 401

    payload = request.get_json(silent=True) or {}
    # Minimal validation
    title = str(payload.get("title", "")).strip()[:200]
    body = str(payload.get("body", "")).strip()[:5000]
    exchange = str(payload.get("exchange", "")).strip()[:50]
    symbol = str(payload.get("symbol", "")).strip()[:50]
    direction = str(payload.get("direction", "")).strip()[:20]
    timeframe = str(payload.get("timeframe", "")).strip()[:20]
    confidence = str(payload.get("confidence", "")).strip()[:10]
    tags = str(payload.get("tags", "")).strip()[:500]

    if not title or not symbol or not direction:
        return jsonify({"ok": False, "error": "missing_required_fields"}), 400

    now = datetime.utcnow().isoformat()
    status = "published"
    published_at = now
    created_by = str(payload.get("created_by", "temtobot")).strip()[:120] or "temtobot"

    con = db()
    con.execute(
        "INSERT INTO signals (title,body,exchange,symbol,direction,timeframe,confidence,status,created_by,created_at,updated_at,published_at,tags) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (title, body, exchange, symbol, direction, timeframe, confidence, status, created_by, now, now, published_at, tags),
    )
    con.commit()

    try:
        SIGNALS_WRITTEN_TOTAL.inc()
    except Exception:
        pass

    try:
        audit(created_by, "bot_signal_written", meta=f"symbol={symbol}|dir={direction}|tf={timeframe}")
    except Exception:
        pass

    return jsonify({"ok": True})


@app.get("/api/me")
def api_me():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    limits = plan_limits(u["plan"], u["is_admin"])
    cred = credential_status(u["email"], "pionex")
    return jsonify({
        "email": u["email"],
        "plan": u["plan"],
        "expires": u["expires"],
        "is_admin": u["is_admin"],
        "role": u["role"],
        "email_verified": u["email_verified"],
        "limits": limits,
        "pionex": cred,
        "cred_secret_set": bool(TEMTO_CRED_SECRET),
    })


@app.after_request
def _security_headers(resp):
    # Basic security headers (Phase 3 baseline)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    # Toggle secure cookies when behind HTTPS
    proto = request.headers.get("X-Forwarded-Proto", "").lower()
    if proto == "https":
        app.config["SESSION_COOKIE_SECURE"] = True
    else:
        app.config["SESSION_COOKIE_SECURE"] = False
    return resp

@app.get("/healthz")
def healthz():
    return jsonify({"ok": True})


@app.get("/metrics")
def metrics():
    # Prometheus scrape endpoint
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}



def send_signal_email(to_email: str, subject: str, body: str):
    if not SMTP_HOST:
        print("[TEMTO][MAIL] SMTP not configured. Would send to:", to_email)
        return False
    try:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = SMTP_FROM
        msg["To"] = to_email
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print("[TEMTO][MAIL] Error:", e)
        return False

def notify_users_new_signal(con, signal_id: int):
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    sig = con.execute(
        "SELECT title, body FROM signals WHERE id=? AND status='published'",
        (signal_id,),
    ).fetchone()
    if not sig:
        return
    users = con.execute(
        "SELECT u.email FROM users u "
        "LEFT JOIN notification_prefs n ON u.email=n.user_email "
        "WHERE (n.email_enabled IS NULL OR n.email_enabled=1)"
    ).fetchall()
    for (email,) in users:
        try:
            con.execute(
                "INSERT OR IGNORE INTO signal_notifications (signal_id,user_email,sent_at) VALUES (?,?,?)",
                (signal_id, email, now),
            )
            if con.total_changes > 0:
                send_signal_email(
                    email,
                    f"[TEMTO] New Signal: {sig[0]}",
                    sig[1] + "\n\nCompliance: Signals only."
                )
        except Exception:
            pass
    con.commit()


@app.route("/settings/telegram", methods=["GET", "POST"])
def settings_telegram():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    if request.method == "POST":
        chat_id = request.form.get("chat_id", "").strip()
        enabled = request.form.get("enabled") == "1"
        con = db()
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con.execute(
            "INSERT INTO telegram_prefs (user_email,chat_id,enabled,created_at,updated_at) VALUES (?,?,?,?,?) "
            "ON CONFLICT(user_email) DO UPDATE SET chat_id=excluded.chat_id, enabled=excluded.enabled, updated_at=excluded.updated_at",
            (u["email"], chat_id, 1 if enabled else 0, now, now),
        )
        con.commit()
        con.close()
        flash("Telegram Einstellungen gespeichert.", "ok")
        return redirect(url_for("settings_telegram"))
    con = db()
    row = con.execute(
        "SELECT chat_id, enabled FROM telegram_prefs WHERE user_email=?",
        (u["email"],),
    ).fetchone()
    con.close()
    return render_template(
        "settings_telegram.html",
        chat_id=row[0] if row else "",
        enabled=bool(row[1]) if row else False,
        telegram_enabled=TELEGRAM_ENABLED,
    )

@app.route("/settings/notifications", methods=["GET","POST"])
def settings_notifications():
    ok, obj = require_login()
    if ok is False:
        return obj
    u = obj
    con = db()
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    if request.method == "POST":
        enabled = 1 if request.form.get("email_enabled") == "1" else 0
        con.execute(
            "INSERT INTO notification_prefs (user_email,email_enabled,created_at,updated_at) "
            "VALUES (?,?,?,?) "
            "ON CONFLICT(user_email) DO UPDATE SET email_enabled=?, updated_at=?",
            (u["email"], enabled, now, now, enabled, now),
        )
        con.commit()
        flash("Benachrichtigungen gespeichert.", "ok")
    row = con.execute(
        "SELECT email_enabled FROM notification_prefs WHERE user_email=?",
        (u["email"],)
    ).fetchone()
    con.close()
    enabled = 1 if (row is None or row[0]==1) else 0
    return render_template("settings_notifications.html", email_enabled=enabled)

# --- Telegram helpers (Phase 4.3.2) ---
def send_telegram_message(chat_id: str, text: str):
    if not TELEGRAM_ENABLED:
        return False, "telegram_disabled"
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        r = requests.post(url, json={"chat_id": chat_id, "text": text})
        if r.status_code == 200:
            return True, None
        return False, r.text
    except Exception as e:
        return False, str(e)

def notify_telegram_signal(signal_id: int, title: str):
    if not TELEGRAM_ENABLED:
        return
    con = db()
    rows = con.execute(
        "SELECT user_email, chat_id FROM telegram_prefs WHERE enabled=1"
    ).fetchall()
    con.close()
    text = f"🚨 TEMTO Signal\n\n{title}\n{app_base_url()}/signals/{signal_id}"
    for _, chat_id in rows:
        send_telegram_message(chat_id, text)

if __name__ == "__main__":
    ensure_admin()
    print("[TEMTO] Dashboard: http://127.0.0.1:8080 (dev) / use gunicorn in production")
    if not TEMTO_CRED_SECRET:
        print("[TEMTO] WARNING: TEMTO_CRED_SECRET not set. API keys will be stored with weak obfuscation (base64).")
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT","8080")), debug=(TEMTO_ENV!="production"))

