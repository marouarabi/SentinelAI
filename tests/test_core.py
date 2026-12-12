import json,tempfile,unittest,joblib
from pathlib import Path
from fastapi.testclient import TestClient
from sentinel.schema import Event
from sentinel.sensors import collect,suricata_event
from sentinel.agents import Correlator
from sentinel.memory import Memory
from sentinel.orchestrator import Engine
from sentinel.api import app
from sentinel.evaluate import evaluate
class Core(unittest.TestCase):
    def make(self,source="zeek",time=1.,signal=0.,kind="flow"):
        return Event(source+str(time),time,source,"192.0.2.1",12345,"198.51.100.2",443,"tcp",kind,signal,2.5,15,9)
    def test_key_reverse(self):
        a=self.make();b=self.make();b.src,b.dst=b.dst,b.src;b.sport,b.dport=b.dport,b.sport
        self.assertEqual(a.key(),b.key())
    def test_time_window(self):
        self.assertEqual(len(Correlator(30).group([self.make(time=0),self.make(time=29), self.make(time=58)])),2)
    def test_dedup_and_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"log";r={"ts":10,"id.orig_h":"192.0.2.1","id.orig_p":123,"id.resp_h":"198.51.100.2","id.resp_p":80,"duration":1,"orig_pkts":2,"resp_pkts":3}
            p.write_text(json.dumps(r)+"\n"+json.dumps(r)+"\n{bad\n")
            events,errors,sources=collect([("zeek",p)]);self.assertEqual(len(events),1);self.assertEqual(len(errors),1)
    def test_suricata_flow_filtered(self):self.assertIsNone(suricata_event({"event_type":"flow"}))
    def test_duplicate_sensors_not_double_counted(self):
        a=self.make("suricata",signal=.76,kind="alert");b=self.make("suricata",time=2,signal=.55,kind="alert")
        self.assertEqual(Correlator().score([a,b],.5)[0],.76)
    def test_flow_is_not_alert(self):self.assertEqual(Correlator().score([self.make()],.5),(0,{}))
    def test_graph_bounded_and_memory(self):
        with tempfile.TemporaryDirectory() as d:
            m=Memory(Path(d)/"db");e=Engine(joblib.load("models/model.joblib"),m,backend="python")
            a=self.make("suricata",signal=.72,kind="alert");out=e.run([a]);self.assertEqual(out["iterations"],2); self.assertEqual(out["status"],"review")
            self.assertEqual(len(m.incidents()),1);m.feedback(out["id"],"confirmed","test");self.assertEqual(m.feedbacks()[0]["verdict"],"confirmed")
            with self.assertRaises(ValueError):m.feedback(out["id"],"bad")
    def test_run_outputs(self):
        o=json.loads(Path("results/run.json").read_text(encoding="utf-8"));self.assertEqual(len(o["incidents"]),240);self.assertTrue(all(x["iterations"]<=2 for x in o["incidents"]))
        self.assertTrue(all(all(e["event_id"] for e in i["events"]) for i in o["incidents"]))
    def test_api_and_report(self):
        c=TestClient(app);self.assertEqual(c.get("/").status_code,200);self.assertEqual(c.get("/api/overview").json()["total"],240)
        x=c.get("/api/incidents").json()[0];self.assertEqual(c.get(f'/api/incidents/{x["id"]}/pdf').content[:4],b"%PDF");self.assertEqual(c.get("/api/experiments").status_code,200)
    def test_no_truth_in_events(self):
        events,errors,_=collect([("zeek","data/demo/zeek.jsonl"),("suricata","data/demo/eve.jsonl")]);self.assertFalse(errors);self.assertNotIn("label",events[0].dict())
if __name__=="__main__":unittest.main()
