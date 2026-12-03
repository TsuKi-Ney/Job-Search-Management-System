"""A small end-to-end API check using a temporary database and no AI key."""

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

    assert client.delete(f"/api/applications/{job['id']}").status_code == 204
    assert client.get("/api/interviews").json() == []

print("API smoke test passed")
