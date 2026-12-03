from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json, csv, os, time
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parent
WEB = BASE / "web"
EVENTS = BASE / "data" / "learning_events.jsonl"
HOST, PORT = "127.0.0.1", 8000

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

def event_rows():
    rows = []
    if EVENTS.exists():
        for line in EVENTS.read_text(encoding="utf-8", errors="replace").splitlines():
            try: rows.append(json.loads(line))
            except Exception: pass
    return rows

def safe_count_csv(path):
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return max(0, sum(1 for _ in csv.DictReader(f)))
    except Exception:
        return None

def snapshot():
    events = event_rows()
    models = {
        "core": {"name":"NeuroAdapt Core","description":"Continual-learning engine","status":"Tracking events"},
        "chatbot": {"name":"Chatbot AI","description":"Memory, feedback and knowledge changes","status":"Tracking events"},
        "prediction": {"name":"Prediction AI","description":"StockPredictAI data and model updates","status":"Tracking events"},
        "cybersecurity": {"name":"Cybersecurity AI","description":"Sentinel anomaly and detection activity","status":"Tracking events"}
    }
    counts = {k: 0 for k in models}
    kinds = {"learning_update":0,"adaptation":0,"drift":0,"feedback":0,"memory_update":0,"detection":0}
    for e in events:
        m = str(e.get("model","")).lower()
        if m in counts: counts[m] += 1
        typ = str(e.get("event_type","")).lower()
        if typ in kinds: kinds[typ] += 1
    for key in models:
        if counts[key]:
            models[key]["status"] = "Receiving events"
        models[key]["events"] = counts[key]

    sentinel = read_json(Path("C:/Sentinel/status.json"))
    stock_model = PROJECT.parent / "StockPredictAI" / "models" / "stock_baseline.joblib"
    stock_data = PROJECT.parent / "StockPredictAI" / "data" / "nifty50_features_all.csv"
    sentinel_alerts = safe_count_csv(Path("C:/Sentinel/alerts.csv"))
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "events":len(events),
            "learning_updates":kinds["learning_update"],
            "adaptations":kinds["adaptation"],
            "drift_events":kinds["drift"],
            "feedback_events":kinds["feedback"],
            "memory_updates":kinds["memory_update"],
            "security_detections":kinds["detection"]
        },
        "models":models,
        "integrations":{
            "stock_model_file":stock_model.exists(),
            "stock_dataset_rows":safe_count_csv(stock_data) if stock_data.exists() else None,
            "sentinel_status_available":sentinel is not None,
            "sentinel_alert_rows":sentinel_alerts,
            "sentinel_status":sentinel
        },
        "events":list(reversed(events[-100:]))
    }

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(WEB),**kwargs)
    def do_GET(self):
        if urlparse(self.path).path == "/api/state":
            body=json.dumps(snapshot(),default=str).encode()
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path == "/": self.path="/index.html"
        return super().do_GET()
    def do_POST(self):
        if urlparse(self.path).path != "/api/events":
            self.send_error(404); return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if size > 20000: raise ValueError("payload too large")
            e=json.loads(self.rfile.read(size))
            allowed={"core","chatbot","prediction","cybersecurity"}
            if e.get("model") not in allowed: raise ValueError("invalid model")
            if not e.get("event_type"): raise ValueError("event_type required")
            e["timestamp"]=e.get("timestamp") or datetime.now(timezone.utc).isoformat()
            e["summary"]=str(e.get("summary",""))[:500]
            EVENTS.parent.mkdir(parents=True,exist_ok=True)
            with EVENTS.open("a",encoding="utf-8") as f: f.write(json.dumps(e)+"\n")
            out=b'{"ok":true}'
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out)
        except Exception as ex:
            out=json.dumps({"ok":False,"error":str(ex)}).encode()
            self.send_response(400); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out)

if __name__=="__main__":
    print(f"NeuroAdapt web dashboard: http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
