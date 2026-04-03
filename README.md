# SkillSync AI

Multi-tenant resume intelligence SaaS built with FastAPI, PostgreSQL, Redis, sentence-transformer embeddings, FAISS retrieval, Celery workers, JWT authentication, RBAC, analytics, and async task processing.

## What This Product Does

SkillSync AI helps recruiting teams and candidates answer four practical questions:

- Which resume version is strongest for a role?
- How well does a resume match a job posting semantically, not just lexically?
- Which jobs are most relevant for a candidate?
- What skills are consistently missing across an organization’s talent pipeline?

## SaaS Capabilities

- Multi-tenant organizations with strict tenant scoping
- JWT authentication and role-based access for `admin`, `recruiter`, and `user`
- Resume versioning with historical comparisons
- Semantic job matching with adjusted score learning from feedback
- Top-N job recommendations using embeddings and similarity search
- Polling and WebSocket task updates for async workflows
- Analytics APIs for score trends and missing skill hotspots
- Search filters across skills, score thresholds, and experience keywords
- Redis-backed cache plus Celery worker processing

## Architecture

```text
                        +----------------------+
                        |  Browser / API Client|
                        +----------+-----------+
                                   |
                                   v
                         +---------+----------+
                         | FastAPI API Layer  |
                         | auth / resumes /   |
                         | jobs / analysis /  |
                         | analytics / tasks  |
                         +---------+----------+
                                   |
              +--------------------+--------------------+
              |                    |                    |
              v                    v                    v
      +-------+------+    +--------+-------+    +-------+-------+
      | Auth Service |    | Domain Services |    | Task Service  |
      | JWT + RBAC   |    | resumes/jobs/   |    | async state   |
      +-------+------+    | analysis/feedbk |    +-------+-------+
              |           +--------+--------+            |
              |                    |                     |
              v                    v                     v
      +-------+------+    +--------+---------+   +------+--------+
      | PostgreSQL   |    | Semantic Matcher |   | Celery Worker |
      | tenant data  |    | embeddings + RAG |   | Redis broker  |
      +-------+------+    +--------+---------+   +------+--------+
              |                    |                     |
              |                    v                     |
              |            +-------+-------+             |
              |            | FAISS Vector   |<-----------+
              |            | Store          |
              |            +-------+--------+
              |                    |
              +--------------------+-------------------+
                                   |
                                   v
                             +-----+------+
                             | Redis      |
                             | cache/bus  |
                             +------------+
```

## Service Layer

- `core/`
  - configuration, DB setup, JWT, dependency injection, rate limiting, Celery bootstrap
- `models/`
  - organizations, users, resumes, resume versions, jobs, analyses, feedback, tasks
- `services/auth.py`
  - org onboarding, login, user creation
- `services/resume.py`
  - versioned uploads, search, historical comparison
- `services/jobs.py`
  - job creation and recommendation ranking
- `services/analysis.py`
  - tenant-aware semantic analysis orchestration
- `services/feedback.py`
  - helpful/not-helpful loop used to adjust future scoring
- `services/analytics.py`
  - trend and aggregate reporting
- `workers/tasks.py`
  - async indexing and analysis execution

## Data Model

- `Organization`
  - tenant boundary
- `User`
  - org-scoped identity with role
- `Resume`
  - logical candidate profile
- `ResumeVersion`
  - immutable upload snapshot with extracted skills
- `JobPosting`
  - org job catalog
- `AnalysisResult`
  - match output between a specific resume version and job posting
- `Feedback`
  - user signal on whether a match was helpful
- `ProcessingTask`
  - async workflow progress and failure tracking

## Matching and Recommendation Logic

### Match Score

```text
55% semantic similarity
25% skill alignment
10% keyword alignment
10% context alignment
```

### Adjusted Score

The raw match score is adjusted by organization-level feedback. Helpful feedback on analyses with similar matched keywords nudges future scores upward; unhelpful feedback nudges them downward. The adjustment is intentionally capped so the learning loop is stable and auditable.

### Job Recommendation Ranking

For a given resume version, each active job in the tenant catalog is scored using the semantic matcher. Ranking uses:

- semantic similarity to the job description
- overlapping extracted skills
- contextual chunk fit
- explanation text showing why the job ranked well

## Async Processing Model

Two execution modes exist:

- `POST /analyze`
  - synchronous request-response path for simple clients and internal tooling
- `POST /analyze/submit`
  - async SaaS path that creates a `ProcessingTask`, dispatches Celery work, and allows polling or WebSocket tracking

Real-time updates:

- `GET /tasks/{task_id}` for polling
- `WS /ws/tasks/{task_id}?token=<jwt>` for live status streaming

## Security

- JWT bearer auth
- tenant isolation on every org-owned query
- RBAC:
  - `admin`: manage users, jobs, analytics
  - `recruiter`: create jobs, view analytics
  - `user`: upload resumes, request analysis, submit feedback
- upload validation for extension, content type, PDF signature, and size limits
- request tracing with `X-Request-ID`
- rate limiting middleware

## Scaling Strategy

### Horizontal Scaling

- FastAPI instances scale behind a load balancer
- PostgreSQL stores source-of-truth tenant data
- Redis centralizes cache and Celery brokering
- Celery workers scale independently from API nodes
- FAISS is currently in-process; at larger scale this can move to a shared vector service

### Bottlenecks and Fixes

- embedding inference:
  - mitigated with Celery offload, cache reuse, batch-friendly embedding provider
- repeated scoring:
  - mitigated with Redis cache keyed by resume version + job posting
- large job catalogs:
  - mitigated by vector indexing and recommendation precomputation paths
- synchronous file parsing:
  - current path is acceptable for moderate document sizes; next scale step is object storage + async parse task

### Failure Handling

- async task state is durable in PostgreSQL
- worker failures mark tasks as `failed` with error details
- API nodes can restart without losing queued work if Redis and PostgreSQL remain healthy
- cache failures degrade gracefully to compute-on-demand

## Key Endpoints

### Onboard a tenant admin

```bash
curl -X POST http://localhost:8000/auth/register-admin \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "Acme Recruiting",
    "organization_slug": "acme-recruiting",
    "email": "admin@acme.com",
    "full_name": "Acme Admin",
    "password": "supersecure123"
  }'
```

### Upload a resume version

```bash
curl -X POST http://localhost:8000/upload-resume \
  -H "Authorization: Bearer <token>" \
  -F "file=@resume.pdf" \
  -F "title=Senior Backend Resume"
```

### Create a job posting

```bash
curl -X POST http://localhost:8000/jobs \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Senior Backend Engineer",
    "location": "Remote",
    "raw_text": "We need a backend engineer with Python, FastAPI, Docker, PostgreSQL, AWS, and communication skills for scalable SaaS services."
  }'
```

### Start async analysis

```bash
curl -X POST http://localhost:8000/analyze/submit \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "<resume_id>",
    "job_posting_id": "<job_posting_id>"
  }'
```

### Poll task status

```bash
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/tasks/<task_id>
```

### Get top job recommendations

```bash
curl -H "Authorization: Bearer <token>" \
  http://localhost:8000/recommendations/jobs/<resume_id>
```

## Environment

```env
APP_NAME=SkillSync AI
APP_ENV=development
DEBUG=true
LOG_LEVEL=INFO
DATABASE_URL=postgresql+psycopg2://resume_user:resume_password@postgres:5432/resume_matcher
ALLOWED_ORIGINS=*
MAX_UPLOAD_SIZE_BYTES=2500000
ALLOWED_RESUME_EXTENSIONS=.pdf,.txt
SEMANTIC_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
SEMANTIC_BATCH_SIZE=16
CACHE_ENABLED=true
CACHE_TTL_SECONDS=900
REDIS_URL=redis://redis:6379/0
RATE_LIMIT_REQUESTS=60
RATE_LIMIT_WINDOW_SECONDS=60
VECTOR_TOP_K=4
WORKER_TIMEOUT_SECONDS=120
JWT_SECRET_KEY=change-me-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1
CELERY_TASK_ALWAYS_EAGER=false
```

## Local Development

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload
```

## Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

Compose services:

- `api`
- `worker`
- `postgres`
- `redis`

## Testing

```bash
cd backend
pytest -q
```

Current automated coverage includes:

- auth and org onboarding
- tenant-scoped resume upload
- semantic analysis flow
- version history
- recommendations
- feedback and analytics
- async task polling
- matching engine behavior
