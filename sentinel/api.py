"""SOC local en lecture + validation humaine. Pas d'accès shell ni action réseau."""
import json,os,io
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.responses import HTMLResponse,StreamingResponse
from pydantic import BaseModel,Field
from .memory import Memory
ROOT=Path(__file__).resolve().parent.parent
RESULTS=Path(os.getenv("SENTINEL_RESULTS",ROOT/"results"))
app=FastAPI(title="SentinelAI | SOC",version="1.0")
def memory():return Memory(RESULTS/"incidents.db")
def getjson(name):
    p=RESULTS/name
    if not p.exists():raise HTTPException(404,"Lancer le replay d'abord")
    return json.loads(p.read_text(encoding="utf-8"))
class Feedback(BaseModel):
    verdict:str
    note:str=Field(default="",max_length=500)
@app.get("/",response_class=HTMLResponse)
def home():return (ROOT/"sentinel"/"dashboard.html").read_text(encoding="utf-8")
@app.get("/api/overview")
def overview():
    data=getjson("run.json");inc=data.pop("incidents");return {**data,"total":len(inc),"statuses":{s:sum(x["status"]==s for x in inc) for s in ["alert","review","observe"]},"feedback":len(memory().feedbacks())}
@app.get("/api/incidents")
def incidents():return sorted(memory().incidents(),key=lambda x:(-x["score"],x["time"]))
@app.get("/api/experiments")
def experiments():return getjson("ablation.json")
@app.get("/api/ml")
def models():return getjson("ml_synthetic.json")
@app.get("/api/feedback")
def feedbacks():return memory().feedbacks()
@app.post("/api/incidents/{incident_id}/feedback")
def feedback(incident_id:str,body:Feedback):
    try:memory().feedback(incident_id,body.verdict,body.note)
    except (KeyError,ValueError) as e:raise HTTPException(400,str(e))
    return {"saved":True}
@app.get("/api/incidents/{incident_id}/pdf")
def report(incident_id:str):
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from xml.sax.saxutils import escape
    i=next((x for x in memory().incidents() if x["id"]==incident_id),None)
    if not i:raise HTTPException(404,"Incident inconnu")
    buf=io.BytesIO();sty=getSampleStyleSheet()
    content=[Paragraph("SentinelAI - rapport d'incident",sty["Title"])]
    for k in ["id","src","dst","time","score","severity","status","uncertainty","recommendation","signals","investigation","mitre"]:
        content.append(Paragraph(escape(k+": "+str(i[k])),sty["BodyText"]));content.append(Spacer(1,8))
    content.append(Paragraph("Preuves et identifiants",sty["Heading2"]))
    for e in i["events"]:content.append(Paragraph(escape(f'{e["event_id"]} | {e["source"]} | {e["kind"]} | {e["detail"]}'),sty["BodyText"]))
    SimpleDocTemplate(buf).build(content);buf.seek(0)
    return StreamingResponse(buf,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="{incident_id}.pdf"'})
