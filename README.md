# CONTROLBRIDGE-AI

AI-Powered DevSecOps Compliance Evidence Copilot

CONTROLBRIDGE-AI is a production-style MVP for compliance engineering teams that need to turn scattered technical artifacts into audit-ready evidence. The platform ingests repositories, infrastructure-as-code, policies, architecture notes, and pipeline definitions, normalizes that evidence, indexes it locally, and maps it to security controls using Azure OpenAI with an offline-safe fallback path for demos and local validation.

The result is a single workflow that helps security leadership answer practical questions:

- Which controls are supported by engineering evidence today?
- Which controls are only partially evidenced?
- Which gaps should engineering fix first?
- Which evidence snippets support an audit conversation?
- How can governance teams present AI policy and logging coverage to auditors and CISOs?

## Why This Exists

DevSecOps programs rarely fail because evidence does not exist. They fail because evidence is fragmented across code, build pipelines, cloud configuration, policy documents, and tribal knowledge. CONTROLBRIDGE-AI bridges that gap by:

- using Skill Seekers as the ingestion and extraction layer
- turning extracted artifacts into unified evidence documents
- building semantic retrieval over that evidence
- mapping evidence to ISO 27001, NIST CSF, and CIS Controls
- generating executive and auditor-friendly outputs through API and web UI

## Architecture Summary

The repository is organized into four layers:

- Ingestion: `scripts/ingest_with_skill_seekers.py` and `app/services/ingestion_service.py`
- Analysis: `app/services/vector_service.py`, `app/services/azure_openai_service.py`, `app/services/mapping_service.py`, `app/services/scoring_service.py`
- Delivery: FastAPI in `app/main.py` and Streamlit in `ui/streamlit_app.py`
- Reporting: `app/services/reporting_service.py` with Markdown, JSON, and CSV outputs under `data/outputs/`

### Runtime Design

1. Input artifacts are read from `data/sample_inputs/` or a user-supplied folder.
2. Skill Seekers is invoked through `subprocess` using `SKILL_SEEKERS_CMD`.
3. Extracted markdown is consolidated into `data/processed/combined_evidence.json`.
4. Evidence chunks are embedded and stored in a local FAISS index.
5. Each control is mapped to the most relevant evidence.
6. Scores, gaps, rationale, remediation, and reports are written to disk.
7. FastAPI and Streamlit expose the results through API and dashboard views.

## Why Skill Seekers Is Used

Skill Seekers is intentionally not the final product. In this design it serves as the preprocessing and extraction engine that can normalize heterogeneous engineering content before CONTROLBRIDGE-AI performs retrieval, control mapping, scoring, and reporting.

The ingestion service:

- calls Skill Seekers with a clean CLI contract
- logs the command it ran
- continues when one artifact fails
- captures failures in structured summaries
- reads generated `SKILL.md` and `references/*.md`
- merges them into evidence documents with source metadata

If the Skill Seekers CLI is unavailable, the demo path falls back to a local parser so the repository remains runnable after download. That fallback is explicit in logs and summaries; it exists to keep the MVP operable, not to replace the external dependency.

## Quick Start

### Local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# then edit .env with Azure OpenAI values when available

skill-seekers --version

python scripts/seed_sample_data.py
python scripts/ingest_with_skill_seekers.py --input data/sample_inputs --output data/processed
python scripts/build_vector_store.py
python scripts/run_gap_analysis.py
python scripts/generate_report.py

uvicorn app.main:app --reload --port 8000
streamlit run ui/streamlit_app.py
```

### One Click

```bash
chmod +x start.sh
./start.sh
```

`start.sh` will:

- create and activate `.venv` when needed
- install dependencies when they are missing
- clear Python and Streamlit caches
- stop any process already bound to the selected ports
- run the demo pipeline
- start FastAPI on `API_PORT`
- start Streamlit on the provided port or `STREAMLIT_PORT`

### Docker

```bash
cp .env.example .env
docker-compose up --build
```

After startup:

- API: `http://localhost:8000/docs`
- Streamlit: `http://localhost:8501`

## Environment Variables

The application loads configuration from `.env` using `python-dotenv`.

| Variable | Purpose |
| --- | --- |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_DEPLOYMENT` | Chat deployment used for control mapping |
| `AZURE_OPENAI_API_VERSION` | Azure OpenAI API version |
| `EMBEDDING_DEPLOYMENT` | Embedding deployment name |
| `VECTOR_DB_PATH` | Directory where the FAISS index and metadata are stored |
| `CONTROL_LIBRARY_PATH` | Folder containing JSON control libraries |
| `SKILL_SEEKERS_CMD` | Skill Seekers CLI command |
| `USE_MOCK_AI` | Enables deterministic local fallback when Azure is not configured |
| `STREAMLIT_PORT` | Streamlit port for `start.sh` and Docker |
| `API_PORT` | FastAPI port for `start.sh` and Docker |

## Running the Workflow

### 1. Seed the Sample Repository

```bash
python scripts/seed_sample_data.py
```

This verifies the sample inputs and ensures the runtime directories exist.

### 2. Ingest with Skill Seekers

```bash
python scripts/ingest_with_skill_seekers.py --input data/sample_inputs --output data/processed
```

Output files include:

- `data/processed/combined_evidence.json`
- `data/processed/ingestion_summary.json`

### 3. Build the Vector Store

```bash
python scripts/build_vector_store.py
```

FAISS artifacts are written under `data/cache/vector_store/`.

### 4. Run Gap Analysis

```bash
python scripts/run_gap_analysis.py
```

This generates control mappings, summary metrics, and cached analysis artifacts.

### 5. Generate Reports

```bash
python scripts/generate_report.py
```

This writes:

- `data/outputs/audit_report.md`
- `data/outputs/gap_analysis.json`
- `data/outputs/control_mapping.csv`

## API Usage

Launch the API:

```bash
uvicorn app.main:app --reload --port 8000
```

Example requests:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/controls
curl http://localhost:8000/summary
curl "http://localhost:8000/search?query=logging+and+ai+policy"
curl -X POST http://localhost:8000/ingest -H "Content-Type: application/json" -d '{"input_path":"data/sample_inputs"}'
curl -X POST http://localhost:8000/analyze -H "Content-Type: application/json" -d '{"frameworks":["ISO 27001","NIST CSF"]}'
```

## Streamlit Dashboard

Launch the dashboard directly:

```bash
streamlit run ui/streamlit_app.py
```

The dashboard includes:

- portfolio overview and demo notes
- compliance score cards
- framework filters
- high-risk gap review
- evidence search explorer
- detailed control mapping table
- report preview

## CISO Walkthrough

This section is written for a security leader reviewing how the MVP addresses audit readiness for logging and AI governance.

### ISO 27001 A.12.4 Logging

CONTROLBRIDGE-AI ingests:

- application code with structured request and audit logging
- pipeline definitions with test and scan evidence
- Terraform showing diagnostic settings and Log Analytics routing
- architecture documents describing SIEM forwarding and alerting

The system then:

- extracts evidence snippets relevant to logging, monitoring, and retention
- maps those snippets to the ISO logging control
- classifies the control as covered, partial, or missing
- explains the rationale in plain language
- highlights the exact engineering artifacts a reviewer should inspect next

In practice, this shortens the time from “we think we log” to “here is the code, pipeline, cloud configuration, and report trail that demonstrates logging coverage.”

### ISO 27001 A.5.1 Policies for AI

For this showcase, the sample evidence includes an AI governance policy, model review requirements, and approval expectations. CONTROLBRIDGE-AI treats those policy artifacts as evidence and maps them to policy-oriented control requirements.

That means a CISO can see:

- whether an AI policy exists
- whether responsibilities and review cadence are documented
- whether governance is only described in policy or also supported by technical controls
- which remediation actions remain before an AI initiative is audit-ready

### Important Note on ISO Numbering

`A.12.4` refers to the legacy ISO/IEC 27001:2013 logging control language commonly used by auditors and internal control matrices. ISO/IEC 27001:2022 redistributed related topics into different Annex A control numbers. This demo preserves the familiar `A.12.4` framing while still showing how modern engineering evidence supports the same logging objective.

For `A.5.1`, this demo uses the policy-control concept to show AI governance evidence collection. The intent is practical: help a reviewer assess whether AI policy artifacts exist, are versioned, and are traceable to implementation evidence.

## How to Demo to the CISO

1. Open the Streamlit dashboard and show the summary metrics.
2. Filter to `ISO 27001`.
3. Open the logging control and review matched code, Terraform, and architecture evidence.
4. Open the AI policy control and show the linked policy excerpts and remediation narrative.
5. Export the Markdown or CSV report to show audit-readiness output.
6. Open `/docs` on the API to show operational integration potential for other governance tools.

## Testing and Quality

Lint and test locally:

```bash
ruff check .
pytest
```

CI is defined in `.github/workflows/ci.yml`.

## Troubleshooting

- If Skill Seekers is not installed, the ingestion summary will show fallback extraction mode. Install the CLI and set `SKILL_SEEKERS_CMD` to enable the external path.
- If Azure OpenAI variables are missing, set `USE_MOCK_AI=true` for local demo mode or provide the Azure values in `.env`.
- If search returns a vector dimension error, rebuild the index with `python scripts/build_vector_store.py`.
- If Streamlit does not start, rerun `./start.sh 8501` to clear caches and free the target port.
- If the report is empty, run `python scripts/bootstrap_demo.py` to regenerate the full pipeline.

## Deployment Direction

For an Azure-hosted web app, the clean next steps are:

- package this repo into a container image
- deploy to Azure App Service or Azure Container Apps
- attach Azure OpenAI and managed identity-backed secrets
- replace local disk storage with Azure Blob Storage and Azure AI Search if scale demands it

## LangChain Recommendation

LangChain is not necessary for this MVP. The current service boundaries are small, explicit, and easier to test without an orchestration framework. It becomes useful later if you introduce:

- multi-step agent workflows
- evaluator chains
- multiple retrievers across external systems
- more advanced prompt routing and tool calling

For a compliance evidence copilot at MVP stage, direct service classes are easier to operate and explain.

## Future Roadmap

- Add Azure Blob and SQLite or Postgres-backed metadata storage
- Support scheduled ingestion jobs and delta refresh
- Add evidence attestation workflows for control owners
- Extend mapping packs for HITRUST and SOC 2
- Add role-based access controls and audit event exports
- Add Azure deployment manifests for App Service and Container Apps

## Screenshots

Screenshots can be added here later:

- `docs/screenshots/dashboard-overview.png`
- `docs/screenshots/control-detail.png`
- `docs/screenshots/evidence-search.png`
