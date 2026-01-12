from fastapi import FastAPI, Form  # For potential form, but we use JSON
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from datetime import datetime
from math import sin, cos
from typing import List, Dict
import uvicorn
import json

app = FastAPI(title="Women Safety Agentic AI")

# In-memory alert log (persists across requests in dev)
alert_log: List[Dict] = []

class UserData(BaseModel):
    lat: float
    lon: float
    time: str  # ISO e.g. "2026-01-12T22:30:00"
    speed: float  # km/h
    area_risk_level: int  # 1-10

def calculate_risk(data: UserData) -> tuple[int, str]:
    """Rule-based risk scoring (agent 'perception & reasoning')."""
    # Parse time
    dt = datetime.fromisoformat(data.time.replace('Z', '+00:00') if 'Z' in data.time else data.time)
    hour = dt.hour
    
    # Time risk
    if hour >= 22 or hour <= 6:
        time_risk = 30
    elif hour >= 18 or hour <= 8:
        time_risk = 20
    else:
        time_risk = 10
    
    # Speed risk
    if data.speed < 3:
        speed_risk = 30
    elif data.speed < 10:
        speed_risk = 20
    else:
        speed_risk = 10
    
    # Area risk
    area_risk_score = data.area_risk_level * 5
    
    # Location risk (mock geofence)
    loc_norm = (sin(data.lat) + cos(data.lon) + 2) / 4
    loc_risk = int(loc_norm * 40)
    
    total_score = time_risk + speed_risk + area_risk_score + loc_risk
    
    if total_score < 30:
        level = "LOW"
    elif total_score < 60:
        level = "MEDIUM"
    else:
        level = "HIGH"
    
    return total_score, level

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Simple HTML/JS frontend."""
    html = """
    <!DOCTYPE html>
    <html>
    <head><title>Women Safety Agent</title>
    <style>body{font-family:Arial; max-width:800px; margin:50px auto;} input,select,button{width:100%;padding:10px;margin:5px 0;} .result{padding:20px;border:1px solid #ccc;margin:20px 0;} #alerts{max-height:200px;overflow:auto;}</style>
    </head>
    <body>
    <h1>🛡️ Women Safety Agentic AI Demo</h1>
    <p>Enter simulated data. Agent analyzes & acts automatically.</p>
    
    <label>Latitude (-90 to 90):</label><input type="number" id="lat" value="37.7749" step="any">
    <label>Longitude (-180 to 180):</label><input type="number" id="lon" value="-122.4194" step="any">
    <label>Time (YYYY-MM-DDTHH:MM):</label><input type="datetime-local" id="time" value="2026-01-12T22:30">
    <label>Speed (km/h):</label><input type="number" id="speed" value="2.5" step="0.1" min="0">
    <label>Area Risk Level (1-10):</label><select id="area_risk"><option>1</option><option>3</option><option>5</option><option>7</option><option>10</option></select>
    
    <button onclick="analyze()">Analyze Risk</button>
    <button onclick="simulate()">Simulate Random Data</button>
    
    <div id="result"></div>
    <h3>Emergency Alerts Log:</h3>
    <div id="alerts"></div>
    
    <script>
    async function analyze() {
        const data = {
            lat: parseFloat(document.getElementById('lat').value),
            lon: parseFloat(document.getElementById('lon').value),
            time: document.getElementById('time').value + ':00',  // Add seconds
            speed: parseFloat(document.getElementById('speed').value),
            area_risk_level: parseInt(document.getElementById('area_risk').value)
        };
        const res = await fetch('/analyze', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
        const result = await res.json();
        document.getElementById('result').innerHTML = `
            <div class="result">
                <h2>Risk Score: ${result.risk_score} / Level: <strong>${result.risk_level}</strong></h2>
                <p><strong>Action Taken:</strong> ${result.action_taken}</p>
            </div>`;
        updateAlerts();
    }
    
    function simulate() {
        document.getElementById('lat').value = (37 + Math.random()*2).toFixed(4);
        document.getElementById('lon').value = (-122 + Math.random()*0.1).toFixed(4);
        document.getElementById('time').value = '2026-01-12T' + (22 + Math.random()*3).toFixed(0).padStart(2,'0') + ':30';
        document.getElementById('speed').value = (0 + Math.random()*15).toFixed(1);
        document.getElementById('area_risk').value = [3,5,7,10][Math.floor(Math.random()*4)];
        analyze();
    }
    
    async function updateAlerts() {
        const res = await fetch('/alerts');
        const alerts = await res.json();
        document.getElementById('alerts').innerHTML = alerts.map(a => `<div>${a.time}: Alert at ${a.lat},${a.lon} (score ${a.score})</div>`).join('') || 'No alerts.';
    }
    updateAlerts();  // Load initial
    </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.post("/analyze")
async def analyze_risk(data: UserData):
    """Agent endpoint: Analyze → Decide → Act."""
    risk_score, risk_level = calculate_risk(data)
    
    if risk_level == "LOW":
        action_taken = "No action. Situation safe."
    elif risk_level == "MEDIUM":
        action_taken = "⚠️ Warning: Stay alert. Share location with trusted contacts."
    else:  # HIGH: Agent acts autonomously
        alert = {
            "time": data.time,
            "lat": data.lat,
            "lon": data.lon,
            "score": risk_score
        }
        alert_log.append(alert)
        print(f"🚨 EMERGENCY ALERT LOGGED: {data.lat},{data.lon} at {data.time} (score: {risk_score})")  # Console log
        maps_link = f"https://maps.google.com/?q={data.lat},{data.lon}"
        action_taken = f"🚨 Emergency alert sent to contacts/police. Live location: <a href='{maps_link}' target='_blank'>{maps_link}</a>"
    
    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "action_taken": action_taken
    }

@app.get("/alerts")
async def get_alerts():
    """View logged alerts."""
    return alert_log

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
