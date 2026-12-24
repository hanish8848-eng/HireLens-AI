"""Transparent, deterministic resume analysis with optional local embeddings."""
import os
import re
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = {
    "Python": ["python"], "SQL": ["sql"], "Pandas": ["pandas"], "NumPy": ["numpy"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn"], "Deep Learning": ["deep learning"],
    "PyTorch": ["pytorch"], "TensorFlow": ["tensorflow"], "NLP": ["nlp", "natural language processing"],
    "LLMs": ["llm", "llms", "large language models"], "RAG": ["rag", "retrieval augmented generation"],
    "Statistics": ["statistics", "statistical analysis"], "Data Visualization": ["data visualization", "visualisation"],
    "Power BI": ["power bi"], "Tableau": ["tableau"], "Excel": ["excel"],
    "Docker": ["docker"], "Kubernetes": ["kubernetes"], "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"], "GCP": ["gcp", "google cloud"], "Git": ["git", "github"],
    "FastAPI": ["fastapi"], "Flask": ["flask"], "Django": ["django"],
    "JavaScript": ["javascript"], "TypeScript": ["typescript"], "React": ["react", "react.js"],
    "Java": ["java"], "C++": ["c++"], "C#": ["c#"], "Go": ["golang"],
    "PostgreSQL": ["postgresql", "postgres"], "MongoDB": ["mongodb"], "SQLite": ["sqlite"],
    "Spark": ["spark", "pyspark"], "Airflow": ["airflow"], "ETL": ["etl"],
    "MLOps": ["mlops"], "CI/CD": ["ci/cd", "continuous integration"], "Testing": ["pytest", "unit testing", "automated testing"],
    "REST APIs": ["rest api", "restful", "rest apis"], "Linux": ["linux"],
    "Computer Vision": ["computer vision", "opencv", "yolo"], "Communication": ["communication"],
    "Leadership": ["leadership"], "Agile": ["agile", "scrum"], "Model Evaluation": ["model evaluation", "cross validation"],
    "Data Cleaning": ["data cleaning", "data preprocessing"], "GitHub Actions": ["github actions"],
}
SECTION_PATTERNS = {
    "Education": r"education|academic background|qualifications",
    "Skills": r"(?:technical |core )?skills|technologies",
    "Experience / projects": r"(?:work |professional )?experience|(?:academic |personal )?projects|internships?",
}
def skills(text: str) -> list[str]:
    return [name for name, aliases in SKILLS.items() if any(re.search(r"(?<![\w])" + re.escape(a) + r"(?![\w])", text, re.I) for a in aliases)]

@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.getenv("HIRELENS_MODEL", "sentence-transformers/all-MiniLM-L6-v2"), local_files_only=True, trust_remote_code=False, device="cpu")

def similarity(resume: str, job: str):
    if os.getenv("HIRELENS_SEMANTIC", "0") == "1":
        try:
            # Chunk input so later resume sections are not lost to model truncation.
            import numpy as np
            words = resume.split()
            chunks = [" ".join(words[i:i+160]) for i in range(0, len(words), 160)]
            jw = job.split()
            chunks_job = [" ".join(jw[i:i+160]) for i in range(0, len(jw), 160)]
            embeddings = model().encode(chunks + chunks_job, normalize_embeddings=True)
            a = embeddings[:len(chunks)].mean(axis=0)
            b = embeddings[len(chunks):].mean(axis=0)
            score = float(np.dot(a,b) / max(float(np.linalg.norm(a)*np.linalg.norm(b)), 1e-9))
            return round(100 * min(1,max(0,score))), "Sentence Transformers (local embeddings)"
        except Exception:
            pass
    try:
        matrix = TfidfVectorizer(ngram_range=(1,2), stop_words="english", sublinear_tf=True).fit_transform([resume,job])
        return round(100 * float(cosine_similarity(matrix[0],matrix[1])[0,0])), "TF-IDF (lexical fallback)"
    except ValueError:
        return 0, "TF-IDF (lexical fallback)"

def analyze(resume: str, job: str, role: str) -> dict:
    present = skills(resume)
    required = skills(job)
    matched = [s for s in required if s in present]
    missing = [s for s in required if s not in present]
    coverage = round(100 * len(matched) / len(required)) if required else None
    sections = [s for s,p in SECTION_PATTERNS.items() if re.search(r"(?im)^\s*(?:"+p+r")\s*[:\-]?\s*$",resume)]
    structure = round(len(sections)/len(SECTION_PATTERNS)*100)
    evidence_count = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|percent|users?|records?|samples?|rows?|seconds?|hours?|days?|clients?)",resume,re.I))
    evidence = min(100,evidence_count*25)
    sim, method = similarity(resume,job)
    factors = [
        {"label":"Recognized skill coverage","score":coverage,"weight":50,"detail":f"{len(matched)} of {len(required)} recognized job skills appear in the resume." if required else "No catalog skills detected in the job; weight excluded."},
        {"label":"Text relevance","score":sim,"weight":30,"detail":method + " cosine similarity (clamped to 0–100)."},
        {"label":"Section readability","score":structure,"weight":15,"detail":f"{len(sections)} of 3 recognizable section headings."},
        {"label":"Quantified evidence","score":evidence,"weight":5,"detail":f"{evidence_count} recognized numeric impact mentions (up to four rewarded)."},
    ]
    valid = [f for f in factors if f["score"] is not None]
    score = round(sum(f["score"]*f["weight"] for f in valid)/sum(f["weight"] for f in valid))
    recommendations = []
    if missing:
        recommendations.append("If you genuinely have experience with these skills, add concrete examples: "+", ".join(missing)+". Otherwise learn them before claiming them.")
    for s in SECTION_PATTERNS:
        if s not in sections:
            recommendations.append("Add a clearly labeled "+s.lower()+" section if applicable.")
    if evidence < 75:
        recommendations.append("Where accurate, quantify outcomes such as records processed, time saved or evaluation results.")
    recommendations.append("Use concise action-led bullets tailored to the role, and verify all claims yourself.")
    interview = [f"Explain a project where you used {s}. What trade-offs and results did you observe?" for s in matched[:4]]
    interview += [f"How would you learn and apply {s} to a small practical project?" for s in missing[:3]]
    interview += ["Describe a difficult problem you solved. How did you measure success?", "How would you validate your work and communicate its limitations?"]
    roadmap = [{"skill":s,"action":f"Study the fundamentals of {s}, follow official documentation, then build and document a small hands-on project."} for s in missing[:8]]
    if not roadmap:
        roadmap = [{"skill":"Portfolio depth","action":"Extend an existing project with tests, benchmark results and a clear reproducible README."}]
    return {"role":role,"score":score,"similarity":sim,"method":method,"coverage":coverage,"factors":factors,
            "matched":matched,"missing":missing,"recognized":present,"sections":sections,"recommendations":recommendations,
            "interview":interview,"roadmap":roadmap,"notice":"Educational estimate, not a commercial ATS score or hiring decision. Skill mentions do not prove proficiency. No protected demographic attributes are intentionally evaluated."}
