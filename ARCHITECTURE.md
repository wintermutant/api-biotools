# Bioinformatics Tools - Architecture & Implementation Plan

## Overview
Building a full-stack bioinformatics application with:
- Python CLI tool that can be used standalone
- REST API wrapping the CLI functionality
- Web frontend for easy access
- Kubernetes deployment with containerized services

## Repository Structure

### Two Repository Approach
Given the backend serves dual purposes (CLI + API), we're using separate repositories:

1. **`bioinformatics-tools`** (Python)
   - CLI tool (pip-installable)
   - REST API (wraps CLI functionality)
   - Database models and migrations
   - Backend Dockerfile

2. **`biotools-frontend`** (Svelte/TypeScript)
   - Web UI
   - Consumes REST API
   - Frontend Dockerfile

### VSCode Workspace
Create `biotools.code-workspace` to manage both repos:
```json
{
  "folders": [
    { "path": "../bioinformatics-tools" },
    { "path": "../biotools-frontend" }
  ]
}
```

## Tech Stack

### Backend
- **Language**: Python 3.11+
- **API Framework**: FastAPI
  - Auto-generates OpenAPI/Swagger docs
  - Pydantic models for validation
  - Async support for long-running bioinformatics tasks
  - Type hints throughout
- **ORM**: SQLAlchemy
- **Database**: PostgreSQL (or your preference)
- **Server**: Uvicorn

### Frontend
- **Framework**: Svelte + TypeScript
- **Build Tool**: Vite
- **API Client**: Fetch API with generated types

### Infrastructure
- **Containers**: Docker (3 containers: FE, BE, DB)
- **Orchestration**: Kubernetes
- **Local Development**: docker-compose

## Model Synchronization Strategy

### Python → TypeScript Type Generation

**Approach**: OpenAPI specification → TypeScript types

1. FastAPI automatically generates OpenAPI spec at `/openapi.json`
2. Use `openapi-typescript` to generate TypeScript types:

```bash
# In frontend repo
npx openapi-typescript http://localhost:8000/openapi.json -o src/lib/types/api.ts
```

3. Frontend gets full type safety matching backend Pydantic models

**Alternative**: Use `pydantic-to-typescript` for direct Pydantic → TS conversion

## Project Structure

### Backend Repository (`bioinformatics-tools/`)
```
bioinformatics-tools/
├── src/biotools/
│   ├── __init__.py
│   ├── cli/                    # CLI commands
│   │   ├── __init__.py
│   │   └── commands.py
│   ├── core/                   # Core bioinformatics logic
│   │   ├── __init__.py
│   │   ├── sequence.py
│   │   └── analysis.py
│   └── api/                    # FastAPI application
│       ├── __init__.py
│       ├── main.py             # FastAPI app
│       ├── models.py           # Pydantic models
│       ├── routes/
│       └── database.py         # SQLAlchemy setup
├── tests/
├── kubernetes/                 # K8s manifests
│   ├── backend-deployment.yaml
│   ├── frontend-deployment.yaml
│   ├── db-statefulset.yaml
│   └── ingress.yaml
├── docker-compose.yml          # Local dev environment
├── Dockerfile                  # Backend container
├── pyproject.toml             # Project config
└── README.md
```

### Frontend Repository (`biotools-frontend/`)
```
biotools-frontend/
├── src/
│   ├── lib/
│   │   ├── types/
│   │   │   └── api.ts         # Generated from OpenAPI
│   │   └── api/
│   │       └── client.ts      # API client wrapper
│   ├── routes/                # Svelte routes
│   └── app.html
├── static/
├── Dockerfile                 # Frontend container
├── package.json
├── tsconfig.json
└── README.md
```

## Example FastAPI Structure

```python
# src/biotools/cli/commands.py
def analyze_sequence(sequence: str, threshold: float = 0.8) -> dict:
    """Core CLI function - pure Python logic"""
    # Your bioinformatics logic here
    return {"result": "...", "score": 0.95}

# src/biotools/api/models.py
from pydantic import BaseModel

class SequenceRequest(BaseModel):
    sequence: str
    threshold: float = 0.8

class SequenceResponse(BaseModel):
    result: str
    score: float

# src/biotools/api/main.py
from fastapi import FastAPI
from biotools.cli.commands import analyze_sequence
from biotools.api.models import SequenceRequest, SequenceResponse

app = FastAPI(title="Bioinformatics Tools API")

@app.post("/api/analyze", response_model=SequenceResponse)
async def analyze(req: SequenceRequest):
    # Wrap CLI function
    result = analyze_sequence(req.sequence, req.threshold)
    return result
```

## Container Strategy

### Three Containers

1. **Frontend Container**
   - Nginx serving built Svelte app
   - Port 80/443

2. **Backend Container**
   - Python + FastAPI
   - Uvicorn server
   - Port 8000

3. **Database Container**
   - PostgreSQL (or your choice)
   - Persistent volume for data
   - Port 5432

### Local Development (docker-compose.yml)
```yaml
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: biotools
      POSTGRES_USER: biotools
      POSTGRES_PASSWORD: dev_password
    volumes:
      - db_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  backend:
    build: .
    command: uvicorn biotools.api.main:app --reload --host 0.0.0.0
    volumes:
      - ./src:/app/src
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://biotools:dev_password@db:5432/biotools
    depends_on:
      - db

  frontend:
    build: ../biotools-frontend
    ports:
      - "5173:5173"
    volumes:
      - ../biotools-frontend/src:/app/src
    environment:
      VITE_API_URL: http://localhost:8000
    depends_on:
      - backend

volumes:
  db_data:
```

## Kubernetes Deployment

Key resources needed:
- **Deployments**: frontend, backend
- **StatefulSet**: database (with persistent volume)
- **Services**: exposing each component
- **Ingress**: routing external traffic
- **ConfigMaps**: configuration
- **Secrets**: database passwords, API keys

## Development Workflow

1. **Start local environment**: `docker-compose up`
2. **Backend development**:
   - Edit Python code in `bioinformatics-tools/`
   - FastAPI auto-reloads
   - Test CLI: `python -m biotools.cli`
   - Test API: http://localhost:8000/docs
3. **Frontend development**:
   - Edit Svelte code in `biotools-frontend/`
   - Vite HMR updates instantly
   - Access: http://localhost:5173
4. **Type sync**: Run `npx openapi-typescript` when backend models change
5. **Deploy**: Build containers, push to registry, apply K8s manifests

## Next Steps

1. Set up backend repository with FastAPI structure
2. Create initial Pydantic models for your bioinformatics data
3. Set up frontend repository with Svelte + TypeScript
4. Configure OpenAPI → TypeScript generation pipeline
5. Create docker-compose.yml for local development
6. Build Kubernetes manifests for production deployment
7. Set up CI/CD pipeline for both repos

## Benefits of This Architecture

- **CLI remains standalone**: Can be pip-installed and used without the API
- **Type safety**: Frontend TypeScript types sync with backend Pydantic models
- **Independent deployment**: FE and BE can be released separately
- **Developer friendly**: VSCode workspace keeps everything accessible
- **Scalable**: Kubernetes allows horizontal scaling of frontend/backend
- **Modern stack**: FastAPI + Svelte are both excellent developer experiences
