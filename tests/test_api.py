def test_create_and_retrieve_task(client):
    """POST /api/tasks creates a task and GET /api/tasks/<id> retrieves it."""
    create_resp = client.post(
        "/api/tasks",
        json={
            "title": "Build Docker image",
            "description": "Use multi-stage or slim Python 3.12 image",
            "priority": "high",
            "due_date": "2026-12-25",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.get_json()
    task_id = created["task"]["id"]
    assert created["task"]["title"] == "Build Docker image"
    assert created["task"]["status"] == "pending"
    assert created["stats"]["total"] == 1
    assert created["stats"]["pending"] == 1

    get_resp = client.get(f"/api/tasks/{task_id}")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["task"]["title"] == "Build Docker image"


def test_list_search_and_filter_tasks(client):
    """GET /api/tasks supports search query, status, and priority filters."""
    client.post("/api/tasks", json={"title": "Write unit tests", "priority": "high"})
    client.post(
        "/api/tasks",
        json={"title": "Deploy to Render", "priority": "medium", "status": "completed"},
    )
    client.post("/api/tasks", json={"title": "Update README", "priority": "low"})

    all_resp = client.get("/api/tasks")
    assert all_resp.status_code == 200
    assert len(all_resp.get_json()["tasks"]) == 3

    search_resp = client.get("/api/tasks?q=Render")
    assert search_resp.status_code == 200
    assert len(search_resp.get_json()["tasks"]) == 1
    assert search_resp.get_json()["tasks"][0]["title"] == "Deploy to Render"

    status_resp = client.get("/api/tasks?status=completed")
    assert status_resp.status_code == 200
    assert len(status_resp.get_json()["tasks"]) == 1

    priority_resp = client.get("/api/tasks?priority=high")
    assert priority_resp.status_code == 200
    assert len(priority_resp.get_json()["tasks"]) == 1


def test_update_and_toggle_task(client):
    """PATCH /api/tasks/<id> updates fields and /toggle flips status."""
    create_resp = client.post("/api/tasks", json={"title": "Initial title"})
    task_id = create_resp.get_json()["task"]["id"]

    patch_resp = client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Updated title", "priority": "high"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.get_json()["task"]["title"] == "Updated title"
    assert patch_resp.get_json()["task"]["priority"] == "high"

    toggle_done = client.patch(f"/api/tasks/{task_id}/toggle")
    assert toggle_done.status_code == 200
    assert toggle_done.get_json()["task"]["status"] == "completed"
    assert toggle_done.get_json()["stats"]["completed"] == 1

    toggle_pending = client.patch(f"/api/tasks/{task_id}/toggle")
    assert toggle_pending.status_code == 200
    assert toggle_pending.get_json()["task"]["status"] == "pending"
    assert toggle_pending.get_json()["stats"]["pending"] == 1


def test_delete_task(client):
    """DELETE /api/tasks/<id> removes the task and updates stats."""
    create_resp = client.post("/api/tasks", json={"title": "Temporary task"})
    task_id = create_resp.get_json()["task"]["id"]

    del_resp = client.delete(f"/api/tasks/{task_id}")
    assert del_resp.status_code == 200
    assert del_resp.get_json()["stats"]["total"] == 0

    get_resp = client.get(f"/api/tasks/{task_id}")
    assert get_resp.status_code == 404


def test_invalid_inputs_return_400(client):
    """Invalid payloads return 400 with clear validation errors."""
    assert client.post("/api/tasks", json={"title": "   "}).status_code == 400
    assert (
        client.post("/api/tasks", json={"title": "Valid", "priority": "urgent"}).status_code
        == 400
    )
    assert (
        client.post("/api/tasks", json={"title": "Valid", "due_date": "12/31/2026"}).status_code
        == 400
    )
    assert client.post("/api/tasks", data="not-json", content_type="text/plain").status_code == 400


def test_missing_task_returns_404(client):
    """Operations on a nonexistent task ID return 404."""
    assert client.get("/api/tasks/9999").status_code == 404
    assert client.patch("/api/tasks/9999", json={"title": "Nope"}).status_code == 404
    assert client.patch("/api/tasks/9999/toggle").status_code == 404
    assert client.delete("/api/tasks/9999").status_code == 404


def test_stats_endpoint(client):
    """GET /api/stats returns accurate task counts and completion rate."""
    client.post("/api/tasks", json={"title": "Task 1", "status": "completed"})
    client.post("/api/tasks", json={"title": "Task 2", "status": "pending", "priority": "high"})

    resp = client.get("/api/stats")
    assert resp.status_code == 200
    stats = resp.get_json()["stats"]
    assert stats["total"] == 2
    assert stats["completed"] == 1
    assert stats["pending"] == 1
    assert stats["high_priority_pending"] == 1
    assert stats["completion_rate"] == 50.0
