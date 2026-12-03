"""Check auth, account isolation and the core workflow with a temporary database."""

import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

with tempfile.TemporaryDirectory() as folder:
    os.environ["DATABASE_PATH"] = str(Path(folder) / "test.db")
    os.environ["DEEPSEEK_API_KEY"] = ""
    from app import app  # noqa: E402

    client = TestClient(app)
    assert client.get("/api/health").json() == {"ok": True, "ai_configured": False}
    assert client.get("/api/applications").status_code == 401
    response = client.post("/api/auth/register", json={"name": "测试用户", "email": "first@example.com", "password": "strong-pass-123"})
    assert response.status_code == 201, response.text
    first_cookie = client.cookies.get("career_session")
    assert first_cookie and client.get("/api/auth/me").json()["name"] == "测试用户"

    response = client.post("/api/applications", json={"company": "示例科技", "role": "全栈工程师"})
    assert response.status_code == 201, response.text
    job = response.json()
    assert job["status"] == "收藏"

    response = client.patch(f"/api/applications/{job['id']}", json={"status": "面试中"})
    assert response.status_code == 200 and response.json()["status"] == "面试中"

    response = client.post("/api/interviews", json={
        "application_id": job["id"], "round": "技术一面",
        "questions": "介绍你最熟悉的项目\n如何处理并发？",
        "answers": "介绍了个人负责的模块", "notes": "需要更具体地说明结果",
    })
    assert response.status_code == 201, response.text
    interview = response.json()

    response = client.post("/api/ai/review", json={"interview_id": interview["id"]})
    assert response.status_code == 200 and response.json()["source"] == "local_preview"
    assert client.get("/api/interviews").json()[0]["review"]["action_items"]

    second = TestClient(app)
    response = second.post("/api/auth/register", json={"name": "第二用户", "email": "second@example.com", "password": "strong-pass-456"})
    assert response.status_code == 201, response.text
    assert second.get("/api/applications").json() == []
    assert second.get("/api/interviews").json() == []
    assert second.patch(f"/api/applications/{job['id']}", json={"status": "已录用"}).status_code == 404
    assert second.post("/api/interviews", json={"application_id": job["id"], "round": "一面"}).status_code == 404
    assert second.post("/api/ai/review", json={"interview_id": interview["id"]}).status_code == 404

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/applications").status_code == 401
    assert client.post("/api/auth/login", json={"email": "first@example.com", "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "first@example.com", "password": "strong-pass-123"}).status_code == 200
    assert len(client.get("/api/applications").json()) == 1

    assert client.delete(f"/api/applications/{job['id']}").status_code == 204
    assert client.get("/api/interviews").json() == []

print("Auth and workflow smoke test passed")
