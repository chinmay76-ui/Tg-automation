from flask import Flask, render_template, request, jsonify
import subprocess
import os
import signal
import sys
import time
import json

app = Flask(__name__)
PID_FILE = "worker.pid"
WORKER_PATH = "worker.py"

def get_config():
    if not os.path.exists('config.json'):
        return {"delay": 300, "channels": [], "session": ""}
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except:
        return {"delay": 300, "channels": [], "session": ""}

def is_running():
    if not os.path.exists(PID_FILE): return False
    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        return True
    except OSError:
        if os.path.exists(PID_FILE): os.remove(PID_FILE)
        return False

@app.route("/")
def index():
    config = get_config()
    return render_template("index.html", config=config)

@app.route("/api/status")
def status():
    running = is_running()
    config = get_config()
    delay = config.get('delay', 300)
    seconds_left = delay
    
    if running and os.path.exists('timer.txt'):
        try:
            with open('timer.txt', 'r') as f:
                next_run = float(f.read().strip())
            seconds_left = max(0, int(next_run - time.time()))
        except:
            pass
            
    return jsonify({"is_running": running, "seconds_left": seconds_left, "delay": delay})

@app.route("/api/save", methods=["POST"])
def save():
    data = request.json
    config = {
        "delay": int(data.get("delay", 300)),
        "channels": [c.strip() for c in data.get("channels", "").split("\n") if c.strip()],
        "session": data.get("session", "").strip()
    }
    
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=4)
        
    # Also save session to .env format for the worker
    with open('.env', 'w') as f:
        f.write(f"API_ID={os.getenv('API_ID')}\nAPI_HASH={os.getenv('API_HASH')}\nSESSION_STRING={config['session']}")
        
    return jsonify({"status": "success", "message": "Settings Saved Successfully!"})

@app.route("/api/toggle", methods=["POST"])
def toggle():
    if is_running():
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, signal.SIGTERM)
        if os.path.exists(PID_FILE): os.remove(PID_FILE)
        if os.path.exists('timer.txt'): os.remove('timer.txt')
        return jsonify({"is_running": False})
    else:
        open("worker.log", "w").close()
        proc = subprocess.Popen(
            [sys.executable, WORKER_PATH],
            stdout=open("worker.log", "a", encoding="utf-8"),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
        with open(PID_FILE, "w") as f:
            f.write(str(proc.pid))
        return jsonify({"is_running": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)