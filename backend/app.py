"""蓝途求职工作台 API。单用户本地版，密钥仅在服务端读取。"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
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
        """)


app = FastAPI(title="蓝途求职工作台 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=False,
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


def row_dict(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    if "review_json" in item:
        item["review"] = json.loads(item.pop("review_json") or "null")
    return item


def require_row(conn: sqlite3.Connection, table: str, item_id: int) -> sqlite3.Row:
    if table not in ("applications", "interviews"):
        raise ValueError("Invalid table")
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "记录不存在")
    return row


@app.get("/api/health")
def health():
    return {"ok": True, "ai_configured": bool(os.getenv("DEEPSEEK_API_KEY"))}


@app.get("/api/applications")
def list_applications():
    with db() as conn:
        return [row_dict(r) for r in conn.execute("SELECT * FROM applications ORDER BY updated_at DESC, id DESC")]


@app.post("/api/applications", status_code=201)
def create_application(payload: ApplicationIn):
    data = payload.model_dump()
    stamp = now()
    data.update(created_at=stamp, updated_at=stamp)
    columns = ", ".join(data)
    placeholders = ", ".join("?" for _ in data)
    with db() as conn:
        cursor = conn.execute(f"INSERT INTO applications ({columns}) VALUES ({placeholders})", tuple(data.values()))
        return row_dict(require_row(conn, "applications", cursor.lastrowid))


@app.patch("/api/applications/{item_id}")
def update_application(item_id: int, payload: ApplicationPatch):
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(400, "没有需要更新的字段")
    if any(v is None for v in data.values()):
        raise HTTPException(422, "字段不能为 null")
    data["updated_at"] = now()
    with db() as conn:
        require_row(conn, "applications", item_id)
        assignments = ", ".join(f"{key} = ?" for key in data)
        conn.execute(f"UPDATE applications SET {assignments} WHERE id = ?", (*data.values(), item_id))
        return row_dict(require_row(conn, "applications", item_id))


@app.delete("/api/applications/{item_id}", status_code=204)
def delete_application(item_id: int):
    with db() as conn:
        require_row(conn, "applications", item_id)
        conn.execute("DELETE FROM applications WHERE id = ?", (item_id,))


@app.get("/api/interviews")
def list_interviews():
    with db() as conn:
        query = """SELECT i.*, a.company, a.role FROM interviews i
                   JOIN applications a ON a.id = i.application_id
                   ORDER BY i.scheduled_at DESC, i.id DESC"""
        return [row_dict(r) for r in conn.execute(query)]


@app.post("/api/interviews", status_code=201)
def create_interview(payload: InterviewIn):
    data = payload.model_dump()
    stamp = now()
    data.update(review_json="", created_at=stamp, updated_at=stamp)
    with db() as conn:
        require_row(conn, "applications", data["application_id"])
        columns = ", ".join(data)
        placeholders = ", ".join("?" for _ in data)
        cursor = conn.execute(f"INSERT INTO interviews ({columns}) VALUES ({placeholders})", tuple(data.values()))
        return row_dict(require_row(conn, "interviews", cursor.lastrowid))


@app.patch("/api/interviews/{item_id}")
def update_interview(item_id: int, payload: InterviewPatch):
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(400, "没有需要更新的字段")
    if data.get("round") == "":
        raise HTTPException(422, "面试轮次不能为空")
    data["updated_at"] = now()
    with db() as conn:
        require_row(conn, "interviews", item_id)
        if "application_id" in data:
            require_row(conn, "applications", data["application_id"])
        assignments = ", ".join(f"{key} = ?" for key in data)
        conn.execute(f"UPDATE interviews SET {assignments} WHERE id = ?", (*data.values(), item_id))
        return row_dict(require_row(conn, "interviews", item_id))


@app.delete("/api/interviews/{item_id}", status_code=204)
def delete_interview(item_id: int):
    with db() as conn:
        require_row(conn, "interviews", item_id)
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
    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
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
                      "response_format": {"type": "json_object"}, "max_tokens": 1200},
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
async def generate_review(payload: ReviewRequest):
    with db() as conn:
        query = """SELECT i.*, a.company, a.role FROM interviews i
                   JOIN applications a ON a.id = i.application_id WHERE i.id = ?"""
        row = conn.execute(query, (payload.interview_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "面试记录不存在")
        interview = dict(row)
    review = await ai_review(interview)
    with db() as conn:
        conn.execute("UPDATE interviews SET review_json = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(review, ensure_ascii=False), now(), payload.interview_id))
    return review
