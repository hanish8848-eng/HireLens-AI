import io
import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from docx import Document
from reportlab.pdfgen import canvas
from app.main import app, DEMO_RESUME, DEMO_JOB
from app.analysis import analyze, skills
from app.parser import extract
from app.coach import coach

class HireLensTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"HIRELENS_DB":self.tmp.name+"/test.sqlite3","HIRELENS_SEMANTIC":"0","OPENAI_API_KEY":""})
        self.env.start()
        self.client = TestClient(app)
        self.req = {"resume":DEMO_RESUME,"job":DEMO_JOB,"role":"Data Scientist"}
    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()
    def test_health_and_demo(self):
        self.assertEqual(self.client.get("/api/health").json()["status"],"ok")
        self.assertEqual(self.client.get("/api/demo").json()["resume"],DEMO_RESUME)
    def test_analysis_formula(self):
        result = self.client.post("/api/analyze",json=self.req).json()
        self.assertIn("Python",result["matched"])
        self.assertIn("Docker",result["missing"])
        self.assertEqual(result["score"],round(sum(f["score"]*f["weight"] for f in result["factors"])/100))
        self.assertEqual(result["method"],"TF-IDF (lexical fallback)")
        self.assertTrue(result["interview"])
        self.assertTrue(result["roadmap"])
    def test_no_known_job_skills(self):
        r=analyze(DEMO_RESUME,"Unique bespoke woodworking and bespoke craftsmanship","Crafts")
        self.assertIsNone(r["coverage"])
        self.assertTrue(0<=r["score"]<=100)
        valid=[f for f in r["factors"] if f["score"] is not None]
        self.assertEqual(r["score"],round(sum(f["score"]*f["weight"] for f in valid)/sum(f["weight"] for f in valid)))
    def test_skill_boundaries(self):
        self.assertEqual(skills("JavaScript and Python with C++"),["Python","JavaScript","C++"])
    def test_pdf_and_docx(self):
        buffer=io.BytesIO();pdf=canvas.Canvas(buffer)
        pdf.drawString(40,730,"Python and SQL portfolio experience with data science.")
        pdf.save()
        d=Document();d.add_paragraph("Python and SQL portfolio experience with data science.")
        docx=io.BytesIO();d.save(docx)
        for filename,data in [("resume.pdf",buffer.getvalue()),("resume.docx",docx.getvalue())]:
            response=self.client.post("/api/extract",files={"file":(filename,data)})
            self.assertEqual(response.status_code,200,response.text)
            self.assertIn("Python",response.json()["text"])
    def test_invalid_files(self):
        for name,content in [("resume.pdf",b"broken"),("test.png",b"abc"),("big.docx",b"x"*(5*1024*1024+1))]:
            self.assertEqual(self.client.post("/api/extract",files={"file":(name,content)}).status_code,400)
    def test_report(self):
        r=self.client.post("/api/report",json=self.req)
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.assertEqual(r.headers["content-type"],"application/pdf")
    def test_history_is_opt_in_and_clearable(self):
        self.client.post("/api/analyze",json=self.req)
        self.assertEqual(self.client.get("/api/history").json(),[])
        self.client.post("/api/analyze",json={**self.req,"save":True})
        rows=self.client.get("/api/history").json()
        self.assertEqual(len(rows),1)
        self.assertNotIn("Alex Morgan",str(rows))
        self.assertNotIn("role",rows[0])
        self.assertEqual(self.client.delete("/api/history").status_code,200)
        self.assertEqual(self.client.get("/api/history").json(),[])
    def test_optional_ai_no_key(self):
        r=self.client.post("/api/analyze",json={**self.req,"ai":True}).json()
        self.assertIsNone(r["ai_tips"])
        self.assertIn("not configured",r["ai_status"])
    def test_semantic_fallback(self):
        with patch.dict(os.environ,{"HIRELENS_SEMANTIC":"1"}),patch("app.analysis.model",side_effect=RuntimeError("not cached")):
            self.assertEqual(analyze(DEMO_RESUME,DEMO_JOB,"Data Scientist")["method"],"TF-IDF (lexical fallback)")
    def test_semantic_branch_mocked(self):
        import numpy as np
        from unittest.mock import Mock
        mock = Mock()
        mock.encode.return_value = np.array([[1., 0.],[1.,0.]])
        with patch.dict(os.environ,{"HIRELENS_SEMANTIC":"1"}),patch("app.analysis.model",return_value=mock):
            r=analyze(DEMO_RESUME,DEMO_JOB,"Data Scientist")
        self.assertIn("Sentence Transformers",r["method"])
        self.assertEqual(r["similarity"],100)
    def test_external_coach_minimizes_data(self):
        from unittest.mock import Mock
        response=Mock()
        response.json.return_value={"choices":[{"message":{"content":"Practice Docker."}}]}
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake-test-key"}),patch("app.coach.httpx.post",return_value=response) as call:
            r=self.client.post("/api/analyze",json={**self.req,"ai":True}).json()
            sent=str(call.call_args.kwargs["json"])
            self.assertNotIn("Alex Morgan",sent)
            self.assertNotIn("12000",sent)
            self.assertNotIn("Data Scientist",sent)
            self.assertEqual(r["ai_tips"],"Practice Docker.")
    def test_validation(self):
        self.assertEqual(self.client.post("/api/analyze",json={**self.req,"job":"short"}).status_code,422)

if __name__=="__main__":
    unittest.main()
