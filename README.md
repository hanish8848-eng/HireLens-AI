# HireLens AI

> Understand your fit. Build the skills that matter.

A local-first, explainable resume analysis application for students and job seekers. It combines document parsing, NLP skill extraction, text similarity, transparent scoring, personalized preparation, and a React dashboard. Designed as a portfolio project for [hanish8848-eng](https://github.com/hanish8848-eng).

**Not a real ATS or hiring system.** Scores are educational heuristics, not predictions of interviews, acceptance, or candidate quality.

## Features

- PDF and DOCX extraction (up to 5 MB; editable text; OCR not supported).
- Case-insensitive NLP skill catalog with aliases and boundary matching.
- Optional offline Sentence Transformers embeddings (all-MiniLM-L6-v2); default TF-IDF cosine similarity works without a model or API key.
- Explainable weighted compatibility scoring, matched skills, skill gaps, personalized interview questions and learning roadmap.
- Optional OpenAI coaching with explicit opt-in; only recognized skill labels are sent to the API.
- Local SQLite history, opt-in and clearable, storing scores and recognized matched/missing labels only.
- Downloadable PDF analysis report, dark/light responsive UI and fictional demo.
- FastAPI OpenAPI documentation, Docker, GitHub Actions and automated backend tests.

## Quick start — MacBook (Apple Silicon or Intel)

Install Python 3.12 and Node.js 22 LTS (via official installers or Homebrew). Open Terminal in the extracted project:

```bash
cd HireLens-AI
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Keep this terminal running. In a **second Terminal**:

```bash
cd /path/to/HireLens-AI/frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173**. Select **Load sample**, then **Analyze resume**. Try the Skills, Interview, and Roadmap tabs or export a PDF. Use the fictional files in `sample_resumes/` to test upload; the job description is provided as a text file.

The API is at **http://127.0.0.1:8000/docs**. Stop both processes with Ctrl+C. The UI uses Vite's same-origin development proxy; no CORS setup is needed.

## Enable local semantic matching (optional)

The default is lexical TF-IDF. To enable transformer-based semantic relevance, stop the backend and run from `backend/` with its virtual environment activated:

```bash
pip install -r requirements-semantic.txt
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
export HIRELENS_SEMANTIC=1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

The first model download requires internet and disk space. Inference uses the CPU and the local Hugging Face cache; the application won't download a model at request time. Inputs are chunked, averaged and compared by cosine similarity. If loading or encoding fails, the API transparently labels the result as TF-IDF fallback. The two methods are not calibrated to the same scale; compare scores using the same method.

## Optional external AI coaching

Set a valid API key in your backend Terminal (do not put the real key in Git):

```bash
export OPENAI_API_KEY='your-key-here'
export OPENAI_MODEL='gpt-4o-mini'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Check **Enable optional external AI coach** before analysis. Only matched and missing labels from the curated skill catalog are transmitted, never the raw resume, name, role or job description. This may incur API charges. If the key is absent, the request fails, or the API is unavailable, the local analysis still works. Tips are unverified advice and are not used to compute scores. PDF reports contain deterministic local recommendations, not external AI output.

## Docker

Install Docker Desktop, then run from the repository root:

```bash
docker compose up --build
```

Visit **http://127.0.0.1:8000**. Docker uses a Node build stage and a non-root Python runtime with a persistent SQLite volume. The default build uses TF-IDF; enable local transformers with the manual setup above. To enable coaching in Docker, copy `.env.example` to `.env` and fill in the key. Stop with `docker compose down`. To erase the entire history volume as well, use `docker compose down -v`.

## Architecture

```mermaid
flowchart TD
  A[React + Tailwind dashboard] -->|same-origin HTTP| B[FastAPI]
  B --> C[PDF and DOCX text extraction]
  B --> D[NLP skill catalog and scoring]
  D --> E[TF-IDF or local Sentence Transformers]
  D --> F[Recommendations and interview practice]
  B --> G[PDF report generator]
  B -->|explicit opt-in| H[(SQLite summary history)]
  B -->|explicit opt-in; skill labels only| I[Optional OpenAI coach]
```

| Layer | Implementation |
| --- | --- |
| UI | React 18, Vite, Tailwind CSS, responsive CSS |
| API | Python, FastAPI, Pydantic |
| NLP | Regex aliases, scikit-learn TF-IDF, optional Sentence Transformers |
| Documents | PyMuPDF, python-docx, ReportLab |
| Storage | SQLite (Python stdlib) |
| Automation | unittest, FastAPI TestClient, GitHub Actions, Docker |

### Explainable score

| Factor | Base weight | Calculation |
| --- | ---: | --- |
| Recognized skill coverage | 50% | 100 × recognized required skills present ÷ recognized required skills |
| Text relevance | 30% | 100 × cosine similarity, clamped to 0–100 |
| Section readability | 15% | Fraction of three recognized headings: Education, Skills, Experience/Projects |
| Quantified evidence | 5% | 25 points per recognized numeric impact mention, capped at 100 |

Overall score = rounded weighted average of applicable factor scores. If no job skill is recognized, the skill factor is excluded and remaining weights are renormalized. The catalog does not cover every occupation. Mentions can be false positives (including negated skills); format/section checks are limited to extracted text, not visual document layout. No training, identity inference or candidate ranking is performed.

### API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/health | Runtime configuration status |
| GET | /api/demo | Fictional demo inputs |
| POST | /api/extract | Multipart file; extracts editable text |
| POST | /api/analyze | JSON: resume, job, role, save, ai |
| POST | /api/report | Same input; returns PDF |
| GET | /api/history | Last 50 saved summaries |
| DELETE | /api/history | Clear all saved summaries |

### Privacy and deployment limits

By default there is no saved analysis. Uploaded file bytes are processed transiently; framework multipart handling can spool uploads to temporary files, which are closed after processing. No raw file or text is intentionally persisted. User text remains in browser memory until reset/reload. SQLite persists explicitly saved summary scores and skill labels only, not the file, filename, job description, role, or AI output. Browser local storage stores theme preference only.

This is a **single-user, loopback-only demo**, not a hardened public service. APIs have no authentication, and history is shared by whoever can access that server. Use only trusted local documents. Do not expose the service to the internet without authentication, per-user authorization, TLS, reverse-proxy request-size limits, sandboxed document processing, rate limits, CSRF protections and a reviewed retention process. SQLite deletion uses secure-delete but cannot guarantee erasure of backups, filesystems or copies. No OCR, layout fidelity, parser isolation, or accessibility certification is promised.

## Tests and development

From `backend/`:

```bash
python -m unittest discover -s tests -v
```

From `frontend/`:

```bash
npm install
npm run build
```

CI runs both on pushes and pull requests. See [test status](docs/TESTING.md) for the verification performed when this archive was generated.

## Repository layout

```text
HireLens-AI/
  backend/
    app/                API, parser, scoring, coach, PDF, database
    tests/              Integration/logic regression tests
    requirements.txt
    requirements-semantic.txt
  frontend/             React dashboard, styles, Vite & Tailwind configs
  sample_resumes/       Synthetic PDF, DOCX, and job description
  docs/                 Test notes
  .github/workflows/    Continuous integration
  Dockerfile
  compose.yaml
  README.md
```

## Publish to your GitHub (only when you choose)

Create an empty repository named `HireLens-AI` on GitHub (without a generated README). In the extracted root:

```bash
git init
git add .
git commit -m "Initial HireLens AI resume analyzer"
git branch -M main
git remote add origin https://github.com/hanish8848-eng/HireLens-AI.git
git push -u origin main
```

GitHub will prompt for authentication if necessary. Never commit API keys, real resumes, or local history. Add your own screenshots after running the app; personalize the README, extend the skill catalog, and be ready to explain the algorithm in an interview.

## Resume bullet (adapt to your own completed work)

- Developed a local-first resume analysis platform with React and FastAPI, implementing NLP skill extraction, explainable compatibility scoring, optional transformer embeddings, PDF reporting, and opt-in SQLite history with automated API tests.

## License

MIT; see LICENSE. Third-party dependencies and model weights have their own license terms.
