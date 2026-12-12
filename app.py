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
    try:
        with open('accounts.json', 'r') as f:
            return json.load(f)
    except:
        return {"accounts": []}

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
            timer_file = f"timer_{acc['id']}.txt"
            if os.path.exists(timer_file):
                try:
                    with open(timer_file, 'r') as f:
                        next_run = float(f.read().strip())
                    seconds_left = int(next_run - current_time)
                    acc['seconds_left'] = max(0, seconds_left) 
                except:
                    acc['seconds_left'] = acc['delay']
            else:
                acc['seconds_left'] = acc['delay']
        else:
            acc['seconds_left'] = acc['delay']

    return render_template("index.html", accounts=data['accounts'])

@app.route("/add_account", methods=["POST"])
def add_account():
    data = load_accounts()
    new_acc = {
        "id": str(uuid.uuid4())[:8],
        "name": f"Account {len(data['accounts']) + 1}",
        "session": "",
        "channels": [""],
        "delay": 60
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
    timer_file = f"timer_{acc_id}.txt"
    if os.path.exists(timer_file): os.remove(timer_file)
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
    timer_file = f"timer_{acc_id}.txt"
    
    if is_running(acc_id):
        with open(pid_file, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, signal.SIGTERM)
        if os.path.exists(pid_file): os.remove(pid_file)
        if os.path.exists(timer_file): os.remove(timer_file)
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
        return jsonify({"is_running": True})

@app.route("/api/status/<acc_id>")
def status(acc_id):
    running = is_running(acc_id)
    data = load_accounts()
    acc = next((a for a in data['accounts'] if a['id'] == acc_id), None)
    delay = acc['delay'] if acc else 60
    
    seconds_left = delay
    if running and os.path.exists(f"timer_{acc_id}.txt"):
        try:
            with open(f"timer_{acc_id}.txt", 'r') as f:
                next_run = float(f.read().strip())
            seconds_left = max(0, int(next_run - time.time()))
        except:
            pass
            
    return jsonify({"is_running": running, "seconds_left": seconds_left, "delay": delay})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)