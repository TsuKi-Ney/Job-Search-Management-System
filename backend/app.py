"""BluePath 求职工作台 API。账号数据按用户隔离，模型密钥仅在服务端读取。"""

from __future__ import annotations

import json
import os
import sqlite3
import hashlib
import hmac
import secrets
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
from dotenv import dotenv_values, load_dotenv
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DB_PATH = Path(os.getenv("DATABASE_PATH", str(ROOT / "career.db"))).resolve()

STATUSES = ("收藏", "已投递", "面试中", "已录用", "已结束")
PRIORITIES = ("高", "中", "低")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT NOT NULL DEFAULT '',
            salary TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            job_url TEXT NOT NULL DEFAULT '',
            jd TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT '收藏',
            priority TEXT NOT NULL DEFAULT '中',
            applied_at TEXT NOT NULL DEFAULT '',
            next_action TEXT NOT NULL DEFAULT '',
            next_action_at TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
            round TEXT NOT NULL,
            scheduled_at TEXT NOT NULL DEFAULT '',
            mode TEXT NOT NULL DEFAULT '',
            interviewer TEXT NOT NULL DEFAULT '',
            questions TEXT NOT NULL DEFAULT '',
            answers TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            self_rating INTEGER,
            review_json TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
        CREATE INDEX IF NOT EXISTS idx_interviews_scheduled ON interviews(scheduled_at);
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at TEXT NOT NULL
        );
        """)
        # Existing local records remain unassigned rather than being exposed to a new account.
        for table in ("applications", "interviews"):
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            if "user_id" not in columns:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_user ON {table}(user_id)")


app = FastAPI(title="BluePath 求职工作台 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)
init_db()


class ApplicationIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=160)
    location: str = ""
    salary: str = ""
    source: str = ""
    job_url: str = ""
    jd: str = ""
    status: Literal["收藏", "已投递", "面试中", "已录用", "已结束"] = "收藏"
    priority: Literal["高", "中", "低"] = "中"
    applied_at: str = ""
    next_action: str = ""
    next_action_at: str = ""
    notes: str = ""


class ApplicationPatch(BaseModel):
    company: str | None = None
    role: str | None = None
    location: str | None = None
    salary: str | None = None
    source: str | None = None
    job_url: str | None = None
    jd: str | None = None
    status: Literal["收藏", "已投递", "面试中", "已录用", "已结束"] | None = None
    priority: Literal["高", "中", "低"] | None = None
    applied_at: str | None = None
    next_action: str | None = None
    next_action_at: str | None = None
    notes: str | None = None


class InterviewIn(BaseModel):
    application_id: int
    round: str = Field(min_length=1, max_length=80)
    scheduled_at: str = ""
    mode: str = ""
    interviewer: str = ""
    questions: str = ""
    answers: str = ""
    notes: str = ""
    self_rating: int | None = Field(default=None, ge=1, le=5)


class InterviewPatch(BaseModel):
    application_id: int | None = None
    round: str | None = None
    scheduled_at: str | None = None
    mode: str | None = None
    interviewer: str | None = None
    questions: str | None = None
    answers: str | None = None
    notes: str | None = None
    self_rating: int | None = Field(default=None, ge=1, le=5)


class ReviewRequest(BaseModel):
    interview_id: int


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str
    password: str


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        actual = password_hash(password, bytes.fromhex(salt_hex)).split(":", 1)[1]
        return hmac.compare_digest(actual, digest_hex)
    except (ValueError, TypeError):
        return False


def public_user(row: sqlite3.Row) -> dict[str, Any]:
    return {"id": row["id"], "email": row["email"], "name": row["name"], "created_at": row["created_at"]}


def set_session(response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expiry = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(timespec="seconds")
    with db() as conn:
        conn.execute("INSERT INTO sessions(token_hash, user_id, expires_at) VALUES (?, ?, ?)", (token_hash, user_id, expiry))
    response.set_cookie("career_session", token, httponly=True, samesite="lax", max_age=14 * 86400, path="/")


def current_user(career_session: str | None = Cookie(default=None)) -> dict[str, Any]:
    if not career_session:
        raise HTTPException(401, "请先登录")
    token_hash = hashlib.sha256(career_session.encode()).hexdigest()
    with db() as conn:
        row = conn.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
                              WHERE s.token_hash = ? AND s.expires_at > ?""", (token_hash, now())).fetchone()
    if row is None:
        raise HTTPException(401, "登录已过期，请重新登录")
    return public_user(row)


@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterIn, response: Response):
    email = payload.email.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(422, "请输入有效邮箱")
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "请输入昵称")
    with db() as conn:
        first_user = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        try:
            cursor = conn.execute("INSERT INTO users(email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                                  (email, name, password_hash(payload.password), now()))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "该邮箱已注册") from exc
        if first_user:
            # One-time upgrade from the previous local version: keep existing records.
            conn.execute("UPDATE applications SET user_id = ? WHERE user_id IS NULL", (cursor.lastrowid,))
            conn.execute("UPDATE interviews SET user_id = ? WHERE user_id IS NULL", (cursor.lastrowid,))
        user = public_user(conn.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone())
    set_session(response, user["id"])
    return user


@app.post("/api/auth/login")
def login(payload: LoginIn, response: Response):
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email.strip().lower(),)).fetchone()
    if row is None or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(401, "邮箱或密码不正确")
    user = public_user(row)
    set_session(response, user["id"])
    return user


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return user


@app.post("/api/auth/logout", status_code=204)
def logout(response: Response, career_session: str | None = Cookie(default=None)):
    if career_session:
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(career_session.encode()).hexdigest(),))
    response.delete_cookie("career_session", path="/")


def row_dict(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    if "review_json" in item:
        item["review"] = json.loads(item.pop("review_json") or "null")
    return item


def require_row(conn: sqlite3.Connection, table: str, item_id: int, user_id: int) -> sqlite3.Row:
    if table not in ("applications", "interviews"):
        raise ValueError("Invalid table")
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ? AND user_id = ?", (item_id, user_id)).fetchone()
    if row is None:
        raise HTTPException(404, "记录不存在")
    return row


def deepseek_key() -> str:
    # An explicit environment value takes precedence; local .env changes can be picked up
    # without restarting the development server.
    if "DEEPSEEK_API_KEY" in os.environ:
        return os.environ["DEEPSEEK_API_KEY"].strip()
    return str(dotenv_values(ROOT / ".env").get("DEEPSEEK_API_KEY") or "").strip()


@app.get("/api/health")
def health():
    return {"ok": True, "ai_configured": bool(deepseek_key())}


@app.get("/api/applications")
def list_applications(user: dict = Depends(current_user)):
    with db() as conn:
        return [row_dict(r) for r in conn.execute("SELECT * FROM applications WHERE user_id = ? ORDER BY updated_at DESC, id DESC", (user["id"],))]


@app.post("/api/applications", status_code=201)
def create_application(payload: ApplicationIn, user: dict = Depends(current_user)):
    data = payload.model_dump()
    stamp = now()
    data.update(user_id=user["id"], created_at=stamp, updated_at=stamp)
    columns = ", ".join(data)
    placeholders = ", ".join("?" for _ in data)
    with db() as conn:
        cursor = conn.execute(f"INSERT INTO applications ({columns}) VALUES ({placeholders})", tuple(data.values()))
        return row_dict(require_row(conn, "applications", cursor.lastrowid, user["id"]))


@app.patch("/api/applications/{item_id}")
def update_application(item_id: int, payload: ApplicationPatch, user: dict = Depends(current_user)):
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(400, "没有需要更新的字段")
    if any(v is None for v in data.values()):
        raise HTTPException(422, "字段不能为 null")
    data["updated_at"] = now()
    with db() as conn:
        require_row(conn, "applications", item_id, user["id"])
        assignments = ", ".join(f"{key} = ?" for key in data)
        conn.execute(f"UPDATE applications SET {assignments} WHERE id = ?", (*data.values(), item_id))
        return row_dict(require_row(conn, "applications", item_id, user["id"]))


@app.delete("/api/applications/{item_id}", status_code=204)
def delete_application(item_id: int, user: dict = Depends(current_user)):
    with db() as conn:
        require_row(conn, "applications", item_id, user["id"])
        conn.execute("DELETE FROM applications WHERE id = ?", (item_id,))


@app.get("/api/interviews")
def list_interviews(user: dict = Depends(current_user)):
    with db() as conn:
        query = """SELECT i.*, a.company, a.role FROM interviews i
                   JOIN applications a ON a.id = i.application_id
                   WHERE i.user_id = ? AND a.user_id = ?
                   ORDER BY i.scheduled_at DESC, i.id DESC"""
        return [row_dict(r) for r in conn.execute(query, (user["id"], user["id"]))]


@app.post("/api/interviews", status_code=201)
def create_interview(payload: InterviewIn, user: dict = Depends(current_user)):
    data = payload.model_dump()
    stamp = now()
    data.update(user_id=user["id"], review_json="", created_at=stamp, updated_at=stamp)
    with db() as conn:
        require_row(conn, "applications", data["application_id"], user["id"])
        columns = ", ".join(data)
        placeholders = ", ".join("?" for _ in data)
        cursor = conn.execute(f"INSERT INTO interviews ({columns}) VALUES ({placeholders})", tuple(data.values()))
        return row_dict(require_row(conn, "interviews", cursor.lastrowid, user["id"]))


@app.patch("/api/interviews/{item_id}")
def update_interview(item_id: int, payload: InterviewPatch, user: dict = Depends(current_user)):
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(400, "没有需要更新的字段")
    if data.get("round") == "":
        raise HTTPException(422, "面试轮次不能为空")
    data["updated_at"] = now()
    with db() as conn:
        require_row(conn, "interviews", item_id, user["id"])
        if "application_id" in data:
            require_row(conn, "applications", data["application_id"], user["id"])
        assignments = ", ".join(f"{key} = ?" for key in data)
        conn.execute(f"UPDATE interviews SET {assignments} WHERE id = ?", (*data.values(), item_id))
        return row_dict(require_row(conn, "interviews", item_id, user["id"]))


@app.delete("/api/interviews/{item_id}", status_code=204)
def delete_interview(item_id: int, user: dict = Depends(current_user)):
    with db() as conn:
        require_row(conn, "interviews", item_id, user["id"])
        conn.execute("DELETE FROM interviews WHERE id = ?", (item_id,))


def local_review(interview: dict[str, Any]) -> dict[str, Any]:
    questions = [x.strip(" -•\t") for x in interview["questions"].splitlines() if x.strip()]
    return {
        "headline": "已将面试记录整理成可行动的复盘草稿",
        "summary": interview["notes"].strip()[:240] or "先补充面试经过，再生成更具体的复盘。",
        "strengths": ["已记录面试题目，便于后续针对性练习"] if questions else ["已建立面试记录"],
        "improvements": ["逐题补充回答思路、卡住的原因和更好的答案"],
        "action_items": [f"复习：{q[:65]}" for q in questions[:3]] or ["补充面试题目和自己的回答"],
        "follow_up_questions": ["下次如何用一个具体项目说明自己的贡献？"],
        "source": "local_preview",
    }


async def ai_review(interview: dict[str, Any]) -> dict[str, Any]:
    key = deepseek_key()
    if not key:
        return local_review(interview)
    context = {
        "公司": interview["company"], "岗位": interview["role"],
        "轮次": interview["round"], "面试问题": interview["questions"],
        "我的回答": interview["answers"], "补充笔记": interview["notes"],
        "自评分": interview["self_rating"],
    }
    messages = [
        {"role": "system", "content": "你是务实的中文求职面试教练。只基于用户提供的记录分析，不编造面试表现。输出 JSON 对象，字段必须为 headline、summary、strengths、improvements、action_items、follow_up_questions。后四个字段是 2 到 4 条简短字符串数组。若材料不足，请明确指出需要补充什么。"},
        {"role": "user", "content": "请整理这次面试复盘，给出具体、可执行的改进建议。JSON：" + json.dumps(context, ensure_ascii=False)},
    ]
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), "messages": messages,
                      "response_format": {"type": "json_object"}, "max_tokens": 2600},
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            result = json.loads(content)
            for name in ("headline", "summary"):
                if not isinstance(result.get(name), str):
                    raise ValueError("AI 返回格式不完整")
            for name in ("strengths", "improvements", "action_items", "follow_up_questions"):
                if not isinstance(result.get(name), list):
                    raise ValueError("AI 返回格式不完整")
            result["source"] = "deepseek"
            return result
    except (httpx.HTTPError, KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(502, f"AI 复盘暂时失败：{type(exc).__name__}。请稍后重试，面试记录已保存。") from exc


@app.post("/api/ai/review")
async def generate_review(payload: ReviewRequest, user: dict = Depends(current_user)):
    with db() as conn:
        query = """SELECT i.*, a.company, a.role FROM interviews i
                   JOIN applications a ON a.id = i.application_id WHERE i.id = ? AND i.user_id = ? AND a.user_id = ?"""
        row = conn.execute(query, (payload.interview_id, user["id"], user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "面试记录不存在")
        interview = dict(row)
    review = await ai_review(interview)
    with db() as conn:
        conn.execute("UPDATE interviews SET review_json = ?, updated_at = ? WHERE id = ? AND user_id = ?",
                     (json.dumps(review, ensure_ascii=False), now(), payload.interview_id, user["id"]))
    return review
