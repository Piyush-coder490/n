NEUROADAPT WEB MVP
==================

1. Extract this folder directly inside your existing NeuroAdapt folder:
   C:\Users\<you>\NeuroAdapt\NeuroAdapt_Web_MVP

2. Open PowerShell:
   cd "$env:USERPROFILE\NeuroAdapt\NeuroAdapt_Web_MVP"

3. Start the website:
   & "$env:USERPROFILE\NeuroAdapt\.venv\Scripts\python.exe" server.py

4. Open:
   http://127.0.0.1:8000

No additional Python packages are required. The server binds to localhost only.

REAL DATA / LIMITATIONS
-----------------------
The dashboard reads:
- data/learning_events.jsonl (events emitted through /api/events)
- C:\Sentinel\status.json and alerts.csv
- ..\StockPredictAI\models\stock_baseline.joblib
- ..\StockPredictAI\data\nifty50_features_all.csv

A model is not counted as learning just because it generated a response, prediction,
or alert. It must emit an explicit event when its learning state changes.

EVENT API
---------
POST http://127.0.0.1:8000/api/events
JSON example:
{
  "model": "core",
  "event_type": "learning_update",
  "summary": "Adaptive model updated from one labeled stream record."
}

Valid model: core, chatbot, prediction, cybersecurity
Suggested event_type: learning_update, adaptation, drift, feedback,
memory_update, detection, evaluation

Python helper example:
import json, urllib.request
def report_event(model, event_type, summary):
    payload = json.dumps({
        "model": model, "event_type": event_type, "summary": summary
    }).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/events", data=payload,
        headers={"Content-Type":"application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=2).read()

Do not report "learning_update" for ordinary chatbot replies, stock predictions,
or security alerts. Only report actual state changes.
