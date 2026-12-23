from flask import Flask, render_template, request, jsonify
import subprocess
import os
import signal
import json
import sys
import uuid
import requests

app = Flask(__name__)

UPSTASH_URL   = os.getenv("UPSTASH_URL")
UPSTASH_TOKEN = os.getenv("UPSTASH_TOKEN")
REDIS_KEY     = "tg_accounts_data"
DATA_FILE     = "accounts.json"


# ---------------- Storage ----------------
def load_accounts():
    if UPSTASH_URL and UPSTASH_TOKEN:
        try:
            res = requests.get(
                f"{UPSTASH_URL}/get/{REDIS_KEY}",
                headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"},
                timeout=5,
            )
            data = res.json().get("result")
            if data:
                return json.loads(data)
        except Exception as e:
            print("DB Load Error:", e)
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {"accounts": []}


def save_accounts(data):
    if UPSTASH_URL and UPSTASH_TOKEN:
        try:
            requests.post(
                f"{UPSTASH_URL}/set/{REDIS_KEY}",
                headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"},
                data=json.dumps(data),
                timeout=5,
            )
        except Exception as e:
            print("DB Save Error:", e)
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f)
    except Exception as e:
        print("File Save Error:", e)


# ---------------- Worker helpers ----------------
def is_running(acc_id):
    pid_file = f"worker_{acc_id}.pid"
    if not os.path.exists(pid_file):
        return False
    try:
        with open(pid_file, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        return True
    except OSError:
        if os.path.exists(pid_file):
            try:
                os.remove(pid_file)
            except Exception:
                pass
        return False


def start_worker(acc_id):
    log_file = f"worker_{acc_id}.log"
    open(log_file, "w").close()
    proc = subprocess.Popen(
        [sys.executable, "worker.py", acc_id],
        stdout=open(log_file, "a", encoding="utf-8"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    with open(f"worker_{acc_id}.pid", "w") as f:
        f.write(str(proc.pid))


def stop_worker(acc_id):
    pid_file = f"worker_{acc_id}.pid"
    if is_running(acc_id):
        try:
            with open(pid_file, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
        except Exception as e:
            print("Stop error:", e)
    if os.path.exists(pid_file):
        try:
            os.remove(pid_file)
        except Exception:
            pass


# ---------------- Routes ----------------
@app.route("/")
def index():
    data = load_accounts()
    return render_template("index.html", accounts=data["accounts"])


@app.route("/api/status/<acc_id>")
def status(acc_id):
    running = is_running(acc_id)
    history = []
    history_file = f"history_{acc_id}.json"
    if os.path.exists(history_file):
        try:
            with open(history_file, "r") as f:
                history = json.load(f)
        except Exception:
            pass
    return jsonify({"is_running": running, "history": history})


@app.route("/api/logs/<acc_id>")
def logs(acc_id):
    log_file = f"worker_{acc_id}.log"
    if os.path.exists(log_file):
        try:
            with open(log_file, encoding="utf-8", errors="ignore") as f:
                return f.read()[-8000:] or "Log is empty"
        except Exception as e:
            return f"Log read error: {e}"
    return "No log yet"


@app.route("/add_account", methods=["POST"])
def add_account():
    data = load_accounts()
    new_acc = {
        "id": str(uuid.uuid4())[:8],
        "name": f"Account {len(data['accounts']) + 1}",
        "session": "",
        "channels": [""],
        "mode": "copy",
        "delay": 60,
    }
    data["accounts"].append(new_acc)
    save_accounts(data)
    return jsonify({"status": "success"})


@app.route("/delete_account/<acc_id>", methods=["POST"])
def delete_account(acc_id):
    if is_running(acc_id):
        stop_worker(acc_id)
    data = load_accounts()
    data["accounts"] = [a for a in data["accounts"] if a["id"] != acc_id]
    save_accounts(data)
    if os.path.exists(f"history_{acc_id}.json"):
        try:
            os.remove(f"history_{acc_id}.json")
        except Exception:
            pass
    if os.path.exists(f"worker_{acc_id}.log"):
        try:
            os.remove(f"worker_{acc_id}.log")
        except Exception:
            pass
    return jsonify({"status": "success"})


@app.route("/save_account/<acc_id>", methods=["POST"])
def save_account(acc_id):
    req = request.json or {}
    data = load_accounts()
    for acc in data["accounts"]:
        if acc["id"] == acc_id:
            acc["name"] = req.get("name", acc.get("name", ""))
            if "session" in req:
                acc["session"] = req["session"]
            acc["channels"] = [c.strip() for c in req.get("channels", []) if c.strip()]
            acc["mode"] = req.get("mode", acc.get("mode", "copy"))
            if "delay" in req:
                acc["delay"] = req["delay"]
            break
    save_accounts(data)
    return jsonify({"status": "success"})


@app.route("/toggle/<acc_id>", methods=["POST"])
def toggle_worker(acc_id):
    if is_running(acc_id):
        stop_worker(acc_id)
        return jsonify({"is_running": False})
    start_worker(acc_id)
    return jsonify({"is_running": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)