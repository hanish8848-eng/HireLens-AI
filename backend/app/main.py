import os
from pathlib import Path
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .parser import extract, MAX_BYTES
from .analysis import analyze
from .coach import coach
from .report import make_report
from . import storage

app = FastAPI(title="HireLens AI",version="1.0.0")

DEMO_RESUME = """Alex Morgan
EDUCATION
B.Tech Artificial Intelligence and Data Science
SKILLS
Python, SQL, Pandas, NumPy, machine learning, Git, FastAPI, data visualization
PROJECTS
Built a sales analysis dashboard using Pandas and SQL; processed 12000 records.
Trained a machine learning classifier and improved F1 score by 12%.
Designed REST APIs and reduced response time by 20%.
"""
DEMO_JOB = """Seeking a junior data scientist with Python, SQL, Pandas, NumPy, machine learning,
statistics, data visualization, Git, Docker, AWS and model evaluation. Build reproducible models,
clean datasets, communicate insights and deliver useful analytics."""

class RequestText(BaseModel):
    resume: str = Field(min_length=40,max_length=60000)
    job: str = Field(min_length=25,max_length=15000)
    role: str = Field(default="Target role",max_length=100)
    save: bool = False
    ai: bool = False

def run(req: RequestText):
    if len(req.resume.strip()) < 40 or len(req.job.strip()) < 25:
        raise HTTPException(422,"Provide meaningful resume and job text.")
    result = analyze(req.resume,req.job,req.role.strip() or "Target role")
    if req.ai:
        result["ai_tips"], result["ai_status"] = coach(result)
    if req.save:
        storage.save(result)
    return result

@app.get("/api/health")
def health():
    return {"status":"ok","semantic_requested":os.getenv("HIRELENS_SEMANTIC","0")=="1","ai_configured":bool(os.getenv("OPENAI_API_KEY"))}

@app.get("/api/demo")
def demo():
    return {"resume":DEMO_RESUME,"job":DEMO_JOB,"role":"Junior Data Scientist"}

@app.post("/api/analyze")
def analyze_text(req: RequestText):
    return run(req)

@app.post("/api/extract")
async def extract_file(file: UploadFile = File(...)):
    try:
        return {"text":extract(file.filename or "",await file.read(MAX_BYTES+1))}
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    finally:
        await file.close()

@app.post("/api/report")
def report(req: RequestText):
    result=analyze(req.resume,req.job,req.role)
    return Response(make_report(result),media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="hirelens-report.pdf"'})

@app.get("/api/history")
def history():
    return storage.history()

@app.delete("/api/history")
def delete_history():
    storage.clear()
    return {"cleared":True}

# Docker serves built frontend on the same origin. Dev mode uses Vite's API proxy.
static = Path(os.getenv("HIRELENS_STATIC","static"))
if static.is_dir():
    app.mount("/",StaticFiles(directory=static,html=True),name="frontend")
