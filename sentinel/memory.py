import sqlite3,json
from pathlib import Path
class Memory:
    def __init__(self,path):
        self.path=str(path);Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript("CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY, body TEXT NOT NULL); CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, incident TEXT NOT NULL, verdict TEXT NOT NULL, note TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP);")
    def connect(self): return sqlite3.connect(self.path)
    def save(self,incident):
        with self.connect() as c:c.execute("INSERT OR REPLACE INTO incidents VALUES (?,?)",(incident["id"],json.dumps(incident,ensure_ascii=False)))
    def incidents(self):
        with self.connect() as c:return [json.loads(x[0]) for x in c.execute("SELECT body FROM incidents ORDER BY id")]
    def history(self,src,before,limit=20):
        return sorted([i for i in self.incidents() if i["src"]==src and i["time"]<before],key=lambda i:i["time"],reverse=True)[:limit]
    def feedback(self,id,verdict,note=""):
        if verdict not in ("confirmed","rejected","uncertain"):raise ValueError("verdict invalide")
        with self.connect() as c:
            if not c.execute("SELECT 1 FROM incidents WHERE id=?",(id,)).fetchone():raise KeyError(id)
            c.execute("INSERT INTO feedback(incident,verdict,note) VALUES (?,?,?)",(id,verdict,str(note)[:500]))
    def feedbacks(self):
        with self.connect() as c:return [{"incident":i,"verdict":v,"note":n,"at":a} for i,v,n,a in c.execute("SELECT incident,verdict,note,at FROM feedback ORDER BY id")]
