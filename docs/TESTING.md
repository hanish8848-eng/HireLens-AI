# Verification — December 24, 2026

## Results

| Check | Result |
| --- | --- |
| Python backend unit and API integration tests | 13/13 passed |
| React / Tailwind production build | Passed (Vite 6.4.6) |
| Chromium smoke test against built UI served by FastAPI | Passed |
| Sample resume analysis (TF-IDF) | 56/100, 7 of 11 recognized job skills matched |
| ZIP integrity | Verified when packaging |
| Real Sentence Transformers model inference | Not run (optional dependency/model not installed); mocked embedding path and fallback tested |
| Live OpenAI API | Not called (no key); mocked request, minimization and unconfigured fallback tested |
| Docker image build / GitHub Actions hosted runs | Not run in this workspace; configuration supplied |

Backend tests cover score math, no recognized job skills, skill boundaries, parsing PDF/DOCX, invalid/oversize uploads, PDF export, SQLite opt-in and deletion, input validation, optional AI behavior, mocked semantic embeddings and fallback. Browser smoke exercised demo loading, score display, result tabs, report download, history clearing, DOCX extraction, light mode, 390px width without horizontal page overflow and absence of JavaScript runtime errors.

## Reproduce

Run backend tests as described in README. Install browser test dependencies in the activated Python environment, then build the UI and run from the root:

```bash
pip install playwright
python -m playwright install chromium
(cd frontend && npm ci && npm run build)
python scripts/browser_smoke.py
```

The script starts a temporary loopback server on port 8766 and uses a temporary SQLite database. It closes the browser and server at the end. Optional `CHROMIUM_PATH` allows a custom Chromium executable.

These checks are smoke and regression tests; they are not a production security assessment or accuracy benchmark.
