from flask import Flask, render_template, request, jsonify
import subprocess
import os
import signal
import json
import sys
import uuid
import time

app = Flask(__name__)

def load_accounts():
    if not os.path.exists('accounts.json'):
        return {"accounts": []}
    with open('accounts.json', 'r') as f:
        return json.load(f)

def save_accounts(data):
    with open('accounts.json', 'w') as f:
        json.dump(data, f, indent=4)

def is_running(acc_id):
    pid_file = f"worker_{acc_id}.pid"
    if not os.path.exists(pid_file): return False
    try:
        with open(pid_file, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        return True
    except OSError:
        if os.path.exists(pid_file): os.remove(pid_file)
        return False

@app.route("/")
def index():
    data = load_accounts()
    current_time = time.time()
    
    for acc in data['accounts']:
        acc['is_running'] = is_running(acc['id'])
        
        if acc['is_running']:
            # If the worker is just starting and hasn't saved a time yet
            if 'next_run' not in acc or acc['next_run'] == 0:
                acc['next_run'] = current_time + acc['delay']
            
            # Calculate exact seconds left
            seconds_left = int(acc['next_run'] - current_time)
            # If it's negative (lag), just set it to 0. Don't instantly reset it to delay.
            acc['seconds_left'] = max(0, seconds_left) 
        else:
            acc['seconds_left'] = acc['delay']

    return render_template("index.html", accounts=data['accounts'])

@app.route("/add_account", methods=["POST"])
def add_account():
    data = load_accounts()
    new_acc = {
        "id": str(uuid.uuid4())[:8],
        "name": "New Account",
        "session": "",
        "channels": [""],
        "delay": 60,
        "status": "stopped",
        "next_run": 0
    }
    data['accounts'].append(new_acc)
    save_accounts(data)
    return jsonify({"status": "success"})

@app.route("/delete_account/<acc_id>", methods=["POST"])
def delete_account(acc_id):
    if is_running(acc_id):
        toggle_worker(acc_id) 
    data = load_accounts()
    data['accounts'] = [a for a in data['accounts'] if a['id'] != acc_id]
    save_accounts(data)
    return jsonify({"status": "success"})

@app.route("/save_account/<acc_id>", methods=["POST"])
def save_account(acc_id):
    req = request.json
    data = load_accounts()
    for acc in data['accounts']:
        if acc['id'] == acc_id:
            acc['name'] = req.get('name', acc['name'])
            acc['session'] = req.get('session', acc['session'])
            acc['channels'] = [c.strip() for c in req.get('channels', []) if c.strip()]
            acc['delay'] = int(req.get('delay', 60))
            break
    save_accounts(data)
    return jsonify({"status": "success"})

@app.route("/toggle/<acc_id>", methods=["POST"])
def toggle_worker(acc_id):
    pid_file = f"worker_{acc_id}.pid"
    data = load_accounts()
    
    if is_running(acc_id):
        with open(pid_file, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, signal.SIGTERM)
        if os.path.exists(pid_file): os.remove(pid_file)
        for acc in data['accounts']:
            if acc['id'] == acc_id: 
                acc['status'] = 'stopped'
                acc['next_run'] = 0
        save_accounts(data)
        return jsonify({"is_running": False})
    else:
        log_file = f"worker_{acc_id}.log"
        open(log_file, "w").close()
        proc = subprocess.Popen(
            [sys.executable, "worker.py", acc_id],
            stdout=open(log_file, "a", encoding="utf-8"),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
        with open(pid_file, "w") as f:
            f.write(str(proc.pid))
        for acc in data['accounts']:
            if acc['id'] == acc_id: acc['status'] = 'running'
        save_accounts(data)
        return jsonify({"is_running": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)