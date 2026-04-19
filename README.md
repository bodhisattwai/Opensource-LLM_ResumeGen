# AI Resume Backend — Documentation

> AI-powered resume scoring, optimization, and job matching API.  
> Built with FastAPI · ChromaDB · Sentence Transformers · Ollama

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Local Development Setup](#local-development-setup)
- [VPS Deployment Guide](#vps-deployment-guide)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
  - [Health Check](#1-health-check)
  - [Score Resume](#2-score-resume)
  - [Optimize Resume](#3-optimize-resume)
  - [Match Jobs](#4-match-jobs)
  - [Ingest Job](#5-ingest-job)
  - [Run Pipeline](#6-run-pipeline)
- [n8n Integration Guide](#n8n-integration-guide)
  - [Ingest Jobs from Google Sheets](#workflow-1--ingest-jobs-from-google-sheets)
  - [Score & Optimize a Single Resume](#workflow-2--score--optimize-a-single-resume)
  - [Full Pipeline Automation](#workflow-3--full-pipeline-automation)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

---

## Overview

This backend provides an AI-powered career assistance API that:

1. **Scores** how well a resume matches a specific job description (0–100 scale with LLM-generated explanations)
2. **Optimizes** a resume to better target a given JD, with built-in anti-hallucination guards
3. **Matches** a resume against a vector database of jobs using semantic search
4. **Pipelines** all of the above end-to-end: retrieve → score → filter → optimize → rank

The system uses a local Ollama LLM for text generation and the `BAAI/bge-m3` embedding model for semantic similarity.

---

## Architecture

```
┌─────────────┐       ┌───────────────────────────────────────────┐
│   Client    │       │           AI Resume Backend               │
│  (n8n /     │ HTTP  │                                           │
│   Browser / ├──────►│  FastAPI ─── Routes (/api/v1/...)         │
│   curl)     │       │               │                           │
└─────────────┘       │          Services Layer                   │
                      │         ┌──────┼──────┐                   │
                      │         ▼      ▼      ▼                   │
                      │   Embedding  Scoring  Resume              │
                      │   Service    Service  Service              │
                      │      │         │        │                  │
                      │      ▼         ▼        ▼                  │
                      │  ┌────────┐ ┌────────┐                    │
                      │  │ChromaDB│ │ Ollama │                    │
                      │  │(Vector)│ │ (LLM)  │                    │
                      │  └────────┘ └────────┘                    │
                      └───────────────────────────────────────────┘
```

---

## Tech Stack

| Component        | Technology                             |
|------------------|----------------------------------------|
| Web Framework    | FastAPI + Uvicorn                      |
| Vector Database  | ChromaDB (persistent, local storage)   |
| Embeddings       | `BAAI/bge-m3` via `sentence-transformers` |
| LLM              | Ollama (default: `llama3.2`)           |
| Validation       | Pydantic v2                            |
| Containerization | Docker + Docker Compose                |

---

## Local Development Setup

### Prerequisites

- **Python 3.11+**
- **Ollama** — [Download here](https://ollama.com/)

### Step-by-Step

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd ai-resume-backend

# 2. Create a virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start Ollama and pull the model
ollama serve          # in a separate terminal
ollama pull llama3.2

# 5. Configure environment (optional — defaults work for local dev)
copy .env.example .env   # edit if needed

# 6. Start the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is now live at `http://localhost:8000`.  
Interactive Swagger docs: `http://localhost:8000/docs`

---

## VPS Deployment Guide

This section covers deploying the AI Resume Backend on a fresh **Ubuntu 22.04+ VPS** (DigitalOcean, Hetzner, AWS EC2, etc.).

### 1. Server Requirements

| Resource | Minimum  | Recommended |
|----------|----------|-------------|
| RAM      | 4 GB     | 8 GB        |
| CPU      | 2 vCPU   | 4 vCPU      |
| Disk     | 20 GB    | 40 GB SSD   |
| GPU      | Not required | NVIDIA GPU (for faster Ollama) |

> **Note:** The `BAAI/bge-m3` embedding model loads ~1.5 GB into RAM. Ollama's `llama3.2` needs ~2–4 GB. Plan for at least 4 GB RAM.

### 2. Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python & pip
sudo apt install -y python3.11 python3.11-venv python3-pip git

# Install Docker & Docker Compose (recommended method)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# Log out and back in for group change to take effect
```

### 3. Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh

# Pull the LLM model
ollama pull llama3.2

# Verify it's running
curl http://localhost:11434/api/tags
```

### 4. Deploy with Docker (Recommended)

```bash
# Clone repository
git clone <your-repo-url>
cd ai-resume-backend

# Build and start
docker-compose up -d --build

# Pull the model inside the Ollama container
docker exec ollama ollama pull llama3.2

# Check health
curl http://localhost:8000/health
```

### 5. Deploy Without Docker (Manual)

```bash
# Clone repository
git clone <your-repo-url>
cd ai-resume-backend

# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Create .env file
cat > .env << EOF
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
CHROMA_DB_PATH=./chroma_db
EOF

# Start with production settings
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```

### 6. Set Up as a Systemd Service

Create a service file so the app auto-starts on boot:

```bash
sudo tee /etc/systemd/system/ai-resume-backend.service > /dev/null << 'EOF'
[Unit]
Description=AI Resume Backend
After=network.target ollama.service

[Service]
Type=simple
User=deploy
WorkingDirectory=/home/deploy/ai-resume-backend
Environment="PATH=/home/deploy/ai-resume-backend/.venv/bin:/usr/bin"
ExecStart=/home/deploy/ai-resume-backend/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable ai-resume-backend
sudo systemctl start ai-resume-backend

# Check status
sudo systemctl status ai-resume-backend
```

### 7. Reverse Proxy with Nginx (Optional but Recommended)

```bash
sudo apt install -y nginx

sudo tee /etc/nginx/sites-available/ai-resume-backend > /dev/null << 'EOF'
server {
    listen 80;
    server_name your-domain.com;  # Replace with your domain or IP

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;   # Pipeline can take a few minutes
        proxy_send_timeout 300s;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/ai-resume-backend /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 8. Add SSL with Certbot (Optional)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## Environment Variables

| Variable          | Default                    | Description                          |
|-------------------|----------------------------|--------------------------------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434`   | URL of the Ollama API server         |
| `OLLAMA_MODEL`    | `llama3.2`                 | LLM model used for scoring & optimization |
| `CHROMA_DB_PATH`  | `./chroma_db`              | Directory for persistent ChromaDB storage |

---

## API Reference

**Base URL:** `http://your-server:8000`  
**API Prefix:** All endpoints (except health) are under `/api/v1/`  
**Content-Type:** All `POST` requests accept and return `application/json`

---

### 1. Health Check

Check if the server, Ollama, and ChromaDB are all operational.

```
GET /health
```

**Response:**

```json
{
  "status": "ok",
  "ollama": true,
  "chroma": true,
  "chroma_job_count": 42
}
```

| Field             | Type    | Description                                    |
|-------------------|---------|------------------------------------------------|
| `status`          | string  | `"ok"` if all components are up, `"degraded"` otherwise |
| `ollama`          | boolean | Whether Ollama is reachable                    |
| `chroma`          | boolean | Whether ChromaDB is accessible                 |
| `chroma_job_count`| integer | Number of jobs stored in the vector DB         |

---

### 2. Score Resume

Score how well a resume matches a job description.

```
POST /api/v1/resume/score
```

**Request Body:**

```json
{
  "resume": "Jane Smith\njane@email.com\n\nExperience\n...",
  "jd": "We are hiring a Senior Backend Engineer..."
}
```

| Field    | Type   | Required | Max Length | Description              |
|----------|--------|----------|------------|--------------------------|
| `resume` | string | ✅       | 50,000     | Full resume text         |
| `jd`     | string | ✅       | 50,000     | Full job description     |

**Response:**

```json
{
  "score": 78.5,
  "explanation": "The candidate's 4 years of Python backend experience with FastAPI and PostgreSQL align strongly with the role requirements. However, the resume lacks Kubernetes and Terraform experience which are listed as required skills."
}
```

| Field         | Type   | Description                                          |
|---------------|--------|------------------------------------------------------|
| `score`       | float  | Match score (0–100) based on cosine similarity       |
| `explanation` | string | LLM-generated 3–4 sentence analysis of the match     |

**cURL Example:**

```bash
curl -X POST http://localhost:8000/api/v1/resume/score \
  -H "Content-Type: application/json" \
  -d '{
    "resume": "Jane Smith\nPython Developer\nSkills: Python, FastAPI, PostgreSQL",
    "jd": "Looking for a Python developer with FastAPI experience"
  }'
```

---

### 3. Optimize Resume

Rewrite a resume to better match a specific job description. Includes anti-hallucination guards.

```
POST /api/v1/resume/optimize
```

**Request Body:**

```json
{
  "resume": "Jane Smith\njane@email.com\n\nExperience\n...",
  "jd": "We are hiring a Senior Backend Engineer..."
}
```

| Field    | Type   | Required | Max Length | Description              |
|----------|--------|----------|------------|--------------------------|
| `resume` | string | ✅       | 50,000     | Full resume text         |
| `jd`     | string | ✅       | 50,000     | Full job description     |

**Response:**

```json
{
  "optimized_resume": "Jane Smith\njane@email.com\n\nSummary\n-------\nSenior Backend Developer with 4+ years...\n\nExperience\n----------\n...\n\nGaps\n----\n[MISSING: Kubernetes]\n[MISSING: Terraform]"
}
```

| Field              | Type   | Description                                          |
|--------------------|--------|------------------------------------------------------|
| `optimized_resume` | string | Rewritten resume text, optimized for the given JD    |

> **Anti-Hallucination:** Skills the LLM invents are removed from the Skills section and flagged as `[MISSING: skill_name]` in a Gaps section. Skills the LLM drops are automatically restored.

**cURL Example:**

```bash
curl -X POST http://localhost:8000/api/v1/resume/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "resume": "Jane Smith\nPython Developer\n\nExperience\n----------\nWrote Python scripts\n\nSkills\n------\nPython, Flask, Git",
    "jd": "Looking for a Python developer with FastAPI and Docker experience"
  }'
```

---

### 4. Match Jobs

Find the most similar jobs in the vector database for a given resume.

```
POST /api/v1/jobs/match
```

**Request Body:**

```json
{
  "resume_text": "Jane Smith\nPython Developer...",
  "top_k": 5
}
```

| Field         | Type    | Required | Default | Description                        |
|---------------|---------|----------|---------|------------------------------------|
| `resume_text` | string  | ✅       |         | Full resume text                   |
| `top_k`       | integer | ❌       | 5       | Number of results to return (1–50) |

**Response:**

```json
{
  "matches": [
    {
      "job_id": "job_001",
      "title": "Senior Python Backend Engineer",
      "similarity": 0.8734
    },
    {
      "job_id": "job_003",
      "title": "DevOps Engineer",
      "similarity": 0.6521
    }
  ]
}
```

---

### 5. Ingest Job

Add a job to the vector database. Idempotent — re-posting the same `job_id` updates the existing record.

```
POST /api/v1/jobs/ingest
```

**Request Body:**

```json
{
  "job_id": "job_042",
  "title": "Senior Python Backend Engineer",
  "description": "We are looking for a Python backend engineer with FastAPI, PostgreSQL, and Docker experience..."
}
```

| Field         | Type   | Required | Max Length | Description                   |
|---------------|--------|----------|------------|-------------------------------|
| `job_id`      | string | ✅       | 200        | Unique identifier for the job |
| `title`       | string | ✅       | 500        | Job title                     |
| `description` | string | ✅       | 50,000     | Full job description          |

**Response:**

```json
{
  "status": "indexed",
  "job_id": "job_042"
}
```

**cURL Example:**

```bash
curl -X POST http://localhost:8000/api/v1/jobs/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "job_042",
    "title": "Senior Python Backend Engineer",
    "description": "We are looking for a Python backend engineer..."
  }'
```

---

### 6. Run Pipeline

End-to-end pipeline: retrieves matching jobs → scores each → optimizes resume for jobs above threshold → returns ranked results.

```
POST /api/v1/pipeline/run
```

**Request Body:**

```json
{
  "resume": "Jane Smith\nPython Developer...",
  "top_k": 10,
  "score_threshold": 65.0
}
```

| Field             | Type    | Required | Default | Description                              |
|-------------------|---------|----------|---------|------------------------------------------|
| `resume`          | string  | ✅       |         | Full resume text                         |
| `top_k`           | integer | ❌       | 10      | Number of candidate jobs to retrieve     |
| `score_threshold` | float   | ❌       | 65.0    | Minimum score to include in results (0–100) |

**Response:**

```json
{
  "total_retrieved": 10,
  "total_above_threshold": 3,
  "results": [
    {
      "job_id": "job_001",
      "title": "Senior Python Backend Engineer",
      "score": 85.2,
      "explanation": "Strong alignment with required Python and FastAPI skills...",
      "optimized_resume": "Jane Smith\n..."
    },
    {
      "job_id": "job_005",
      "title": "Full Stack Developer",
      "score": 71.8,
      "explanation": "...",
      "optimized_resume": "Jane Smith\n..."
    }
  ]
}
```

> **Note:** This endpoint can take several minutes depending on how many jobs pass the threshold, since each one requires an LLM call for scoring and another for optimization.

---

## n8n Integration Guide

The AI Resume Backend works perfectly as a headless service called from **n8n** workflows. Below are ready-to-use node configurations for common patterns.

### Prerequisites for n8n

- The AI Resume Backend must be accessible from your n8n instance
- If both run on the same VPS, use `http://localhost:8000`
- If they're on separate servers, use the public URL/IP

---

### Workflow 1 — Ingest Jobs from Google Sheets

Feed job listings from a Google Sheet into the vector database.

**Google Sheets columns:** `job_id | title | description`

#### Step 1: Google Sheets Node (Trigger or Read)

- **Operation:** Read Rows
- **Sheet:** Your jobs spreadsheet
- **Returns:** Each row as a separate item

#### Step 2: HTTP Request Node

Configure the **HTTP Request** node as follows:

| Setting            | Value                                          |
|--------------------|------------------------------------------------|
| **Method**         | `POST`                                         |
| **URL**            | `http://your-server:8000/api/v1/jobs/ingest`   |
| **Authentication** | None                                           |
| **Body Type**      | `JSON`                                         |

**JSON Body:**

```json
{
  "job_id": "={{ $json.job_id }}",
  "title": "={{ $json.title }}",
  "description": "={{ $json.description }}"
}
```

> **Tip:** Use a **SplitInBatches** node before the HTTP Request to avoid overwhelming the server. Set batch size to 5.

---

### Workflow 2 — Score & Optimize a Single Resume

Score a resume against a specific JD and get back an optimized version.

#### Option A: Two Separate Calls

**Node 1 — Score Resume (HTTP Request):**

| Setting        | Value                                          |
|----------------|------------------------------------------------|
| **Method**     | `POST`                                         |
| **URL**        | `http://your-server:8000/api/v1/resume/score`  |
| **Body Type**  | `JSON`                                         |
| **Timeout**    | `120000` (120 seconds)                         |

```json
{
  "resume": "={{ $json.resume_text }}",
  "jd": "={{ $json.job_description }}"
}
```

**Response gives you:** `score` (0–100) and `explanation`.

**Node 2 — Optimize Resume (HTTP Request):**

| Setting        | Value                                            |
|----------------|--------------------------------------------------|
| **Method**     | `POST`                                           |
| **URL**        | `http://your-server:8000/api/v1/resume/optimize` |
| **Body Type**  | `JSON`                                           |
| **Timeout**    | `180000` (180 seconds)                           |

```json
{
  "resume": "={{ $json.resume_text }}",
  "jd": "={{ $json.job_description }}"
}
```

**Response gives you:** `optimized_resume` (the rewritten resume text).

#### Option B: Use an IF Node to Conditionally Optimize

```
[Score Resume] → [IF score > 65] → [Optimize Resume] → [Output]
                                  → [Skip / Log Low Score]
```

In the **IF** node:
- **Condition:** `{{ $json.score }}` → greater than → `65`

---

### Workflow 3 — Full Pipeline Automation

The most powerful integration: send a resume, get back scored + optimized versions for every matching job.

#### Complete n8n Workflow

```
[Trigger] → [Read Resume] → [Pipeline HTTP Request] → [SplitOut Results]
         → [Send Email / Update Sheet]
```

#### Pipeline HTTP Request Node

| Setting        | Value                                             |
|----------------|---------------------------------------------------|
| **Method**     | `POST`                                            |
| **URL**        | `http://your-server:8000/api/v1/pipeline/run`     |
| **Body Type**  | `JSON`                                            |
| **Timeout**    | `600000` (10 minutes — pipeline processes multiple jobs) |

```json
{
  "resume": "={{ $json.resume_text }}",
  "top_k": 10,
  "score_threshold": 65
}
```

> ⚠️ **Important:** Set the HTTP Request **timeout to at least 600 seconds** (600000 ms). The pipeline makes multiple LLM calls and can take several minutes.

#### Processing Results in n8n

The response contains `results` — an array of matched jobs. To work with each result individually:

1. Add a **SplitOut** node after the HTTP Request
2. Set **Field To Split Out** to `results`

Each output item will now have:

```json
{
  "job_id": "job_001",
  "title": "Senior Python Backend Engineer",
  "score": 85.2,
  "explanation": "Strong alignment with...",
  "optimized_resume": "Jane Smith\n..."
}
```

#### Example: Write Results to Google Sheets

After **SplitOut**, add a **Google Sheets** node:

| Setting       | Value                  |
|---------------|------------------------|
| **Operation** | Append Row             |
| **Sheet**     | Your output spreadsheet|

**Column Mapping:**

| Sheet Column        | n8n Expression                     |
|---------------------|------------------------------------|
| Job ID              | `={{ $json.job_id }}`              |
| Title               | `={{ $json.title }}`               |
| Score               | `={{ $json.score }}`               |
| Explanation         | `={{ $json.explanation }}`         |
| Optimized Resume    | `={{ $json.optimized_resume }}`    |

#### Example: Send Results via Gmail

After **SplitOut**, add a **Gmail** node:

| Setting        | Value                                           |
|----------------|-------------------------------------------------|
| **To**         | `user@example.com`                              |
| **Subject**    | `Match: {{ $json.title }} ({{ $json.score }}%)` |
| **Body (HTML)**| See below                                       |

```html
<h2>{{ $json.title }}</h2>
<p><strong>Match Score:</strong> {{ $json.score }}%</p>
<p><strong>Analysis:</strong> {{ $json.explanation }}</p>
<hr>
<h3>Optimized Resume</h3>
<pre>{{ $json.optimized_resume }}</pre>
```

---

### n8n Health Check Workflow

Set up a simple monitoring workflow that checks the backend every 5 minutes:

```
[Cron: */5 * * * *] → [HTTP Request: GET /health] → [IF status ≠ "ok"]
                                                   → [Send Alert Email/Slack]
```

---

### n8n Tips & Best Practices

| Tip | Details |
|-----|---------|
| **Always set timeouts** | LLM calls are slow. Set HTTP Request timeouts to at least 120s for single calls, 600s for pipeline |
| **Use SplitInBatches** | When ingesting many jobs, batch them (5 at a time) to avoid overwhelming the server |
| **Error handling** | Add an **Error Trigger** workflow node to catch HTTP 502 errors (Ollama timeout/unreachable) |
| **Retry on failure** | Enable **Retry On Fail** in the HTTP Request node settings (2 retries, 30s wait) |
| **Caching** | The backend caches embeddings internally — identical resumes/JDs won't re-compute |

---

## Project Structure

```
ai-resume-backend/
├── main.py                          # FastAPI entry point
├── requirements.txt                 # Python dependencies
├── .env                             # Environment config (not committed)
├── .gitignore
├── Dockerfile
├── docker-compose.yml               # App + Ollama sidecar
│
├── prompts/                         # LLM prompt templates
│   ├── scoring_prompt.txt           # Template for resume scoring
│   └── resume_optimization_prompt.txt
│
├── app/
│   ├── api/
│   │   ├── schemas.py               # Pydantic request/response models
│   │   └── routes/
│   │       ├── health.py            # GET  /health
│   │       ├── resume.py            # POST /api/v1/resume/score|optimize
│   │       ├── jobs.py              # POST /api/v1/jobs/match|ingest
│   │       └── pipeline.py          # POST /api/v1/pipeline/run
│   │
│   ├── core/
│   │   ├── config.py                # Pydantic settings (from .env)
│   │   └── logging_config.py        # Centralized logging setup
│   │
│   ├── db/
│   │   ├── chroma_client.py         # Thread-safe ChromaDB singleton
│   │   └── vector_store.py          # CRUD for the jobs collection
│   │
│   ├── services/
│   │   ├── embedding_service.py     # BGE-M3 embeddings with LRU cache
│   │   ├── llm_service.py           # Ollama HTTP client
│   │   ├── scoring_service.py       # Cosine similarity + LLM explanation
│   │   ├── resume_service.py        # Resume optimization + anti-hallucination
│   │   └── pipeline_service.py      # End-to-end orchestrator
│   │
│   └── utils/
│       └── prompt_loader.py         # Reads prompt templates from disk
│
├── tests/
│   ├── test_unit_pure.py            # 21 fast unit tests (no LLM needed)
│   ├── test_pipeline.py             # Integration: end-to-end pipeline
│   ├── test_resume_service.py       # Integration: optimization + anti-hallucination
│   ├── test_scoring.py              # Integration: scoring
│   └── test_vector_store.py         # Integration: ChromaDB CRUD
│
└── chroma_db/                       # Auto-created persistent vector store
```

---

## Testing

```bash
# Pure unit tests — no LLM, no GPU, runs in ~6 seconds
python -m pytest tests/test_unit_pure.py -v

# Integration tests — requires Ollama running with llama3.2
python tests/test_pipeline.py
python tests/test_resume_service.py
python tests/test_vector_store.py
python tests/test_scoring.py
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: pydantic_settings` | Run `pip install -r requirements.txt` |
| `/health` returns `"status": "degraded"` | Check if Ollama is running: `ollama serve` |
| HTTP 502 on `/resume/score` or `/optimize` | Ollama is down or timed out. Check `ollama serve` logs |
| Pipeline takes too long | Reduce `top_k` or increase `score_threshold` to process fewer jobs |
| `No JSON object found in LLM output` | The LLM returned free text instead of JSON. The system retries once automatically |
| ChromaDB errors on startup | Delete `./chroma_db/` and restart — the DB will be recreated empty |
| Port 8000 already in use | Use `--port 8001` or kill the existing process: `lsof -i :8000` |
| Docker: Ollama model not found | Run `docker exec ollama ollama pull llama3.2` |
