def create_job(client, auth_headers, title="Backend Engineer"):
    response = client.post(
        "/jobs",
        headers=auth_headers,
        json={
            "title": title,
            "location": "Remote",
            "raw_text": (
                "We need a backend engineer with Python, FastAPI, SQL, Docker, AWS, "
                "communication, and scalable API ownership experience for a production SaaS platform."
            ),
        },
    )
    assert response.status_code == 201
    return response.json()


def upload_resume(client, auth_headers, text=b"Python FastAPI SQL Docker communication leadership"):
    response = client.post(
        "/upload-resume",
        headers=auth_headers,
        files={"file": ("resume.txt", text, "text/plain")},
        data={"title": "Primary Resume"},
    )
    assert response.status_code == 201
    return response.json()


def test_register_login_and_create_user(client):
    register_response = client.post(
        "/auth/register-admin",
        json={
            "organization_name": "Beta Talent",
            "organization_slug": "beta-talent",
            "email": "admin@beta.com",
            "full_name": "Beta Admin",
            "password": "supersecure123",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json={"email": "admin@beta.com", "password": "supersecure123"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    create_user_response = client.post(
        "/auth/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "email": "recruiter@beta.com",
            "full_name": "Recruiter",
            "password": "supersecure123",
            "role": "recruiter",
        },
    )
    assert create_user_response.status_code == 201
    assert create_user_response.json()["role"] == "recruiter"


def test_upload_resume_and_analyze_flow(client, auth_headers):
    job = create_job(client, auth_headers)
    upload = upload_resume(client, auth_headers)

    analysis_response = client.post(
        "/analyze",
        headers=auth_headers,
        json={
            "resume_id": upload["resume"]["id"],
            "job_posting_id": job["id"],
        },
    )

    assert analysis_response.status_code == 200
    payload = analysis_response.json()
    assert payload["resume_id"] == upload["resume"]["id"]
    assert payload["job_posting_id"] == job["id"]
    assert "aws" in payload["missing_skills"]
    assert payload["adjusted_score"] >= 0

    result_response = client.get(f"/results/{payload['id']}", headers=auth_headers)
    assert result_response.status_code == 200


def test_resume_versioning_search_and_recommendations(client, auth_headers):
    create_job(client, auth_headers, title="Platform Engineer")
    create_job(client, auth_headers, title="ML Engineer")
    first_upload = upload_resume(client, auth_headers)
    second_upload = client.post(
        "/upload-resume",
        headers=auth_headers,
        files={"file": ("resume-v2.txt", b"Python FastAPI SQL Docker AWS NLP leadership", "text/plain")},
        data={"title": "Primary Resume", "resume_id": first_upload["resume"]["id"]},
    )
    assert second_upload.status_code == 201

    versions_response = client.get(f"/resumes/{first_upload['resume']['id']}/versions", headers=auth_headers)
    assert versions_response.status_code == 200
    assert len(versions_response.json()) == 2

    search_response = client.get("/resumes/search?skills=python,docker", headers=auth_headers)
    assert search_response.status_code == 200
    assert search_response.json()

    recommend_response = client.get(f"/recommendations/jobs/{first_upload['resume']['id']}", headers=auth_headers)
    assert recommend_response.status_code == 200
    assert len(recommend_response.json()) >= 1


def test_feedback_analytics_and_compare_history(client, auth_headers):
    job = create_job(client, auth_headers)
    upload = upload_resume(client, auth_headers)

    analysis_response = client.post(
        "/analyze",
        headers=auth_headers,
        json={"resume_id": upload["resume"]["id"], "job_posting_id": job["id"]},
    )
    analysis = analysis_response.json()

    feedback_response = client.post(
        "/feedback",
        headers=auth_headers,
        json={"analysis_result_id": analysis["id"], "helpful": True, "comment": "Good ranking"},
    )
    assert feedback_response.status_code == 201

    trends_response = client.get("/analytics/match-trends", headers=auth_headers)
    missing_response = client.get("/analytics/missing-skills", headers=auth_headers)
    compare_response = client.get(f"/resumes/{upload['resume']['id']}/compare", headers=auth_headers)

    assert trends_response.status_code == 200
    assert missing_response.status_code == 200
    assert compare_response.status_code == 200
    assert compare_response.json()


def test_submit_analysis_task_and_poll_status(client, auth_headers):
    job = create_job(client, auth_headers)
    upload = upload_resume(client, auth_headers)

    response = client.post(
        "/analyze/submit",
        headers=auth_headers,
        json={"resume_id": upload["resume"]["id"], "job_posting_id": job["id"]},
    )
    assert response.status_code == 200
    task_id = response.json()["task_id"]

    task_response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert task_response.status_code == 200
    assert task_response.json()["status"] in {"queued", "running", "completed"}


def test_rejects_unauthenticated_access(client):
    response = client.get("/jobs")
    assert response.status_code == 401
