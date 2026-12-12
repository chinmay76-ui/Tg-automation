import asyncio
import json
import os
import sys
import time
import random
import datetime
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

load_dotenv()

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None

# ── SETTINGS ─────────────────────────────────────────────────────────────────
RESTART_DELAY = 10  # Wait 10 seconds before starting the next cycle
MIN_DELAY_BETWEEN_CHANNELS = 20
MAX_DELAY_BETWEEN_CHANNELS = 40
# ─────────────────────────────────────────────────────────────────────────────

INVISIBLE_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']

async def send_with_spintax(client, target, message):
    spintax = random.choice(INVISIBLE_CHARS)
    try:
        if message.media:
            caption = (message.text or "") + spintax
            await client.send_file(target, message.media, caption=caption)
        else:
            text = (message.text or "") + spintax
            await client.send_message(target, text)
            
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
        return True
    except FloodWaitError as e:
        wait_seconds = e.seconds
        print(f"[{ACCOUNT_ID}] ⚠️ FLOOD WAIT! Sleeping for {wait_seconds} seconds...")
        await asyncio.sleep(wait_seconds)
        return await send_with_spintax(client, target, message)
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [FAIL] {target}: {e}")
        return False

def log_history():
    """Saves the exact time the cycle finished to a history file."""
    now_str = datetime.datetime.now().strftime("%H:%M:%S")
    date_str = datetime.datetime.now().strftime("%d %b")
    history_file = f"history_{ACCOUNT_ID}.json"
    
    history = []
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                history = json.load(f)
        except: pass
    
    # Add new log to the top, keep only the last 10
    history.insert(0, {"date": date_str, "time": now_str})
    history = history[:10]
    
    with open(history_file, 'w') as f:
        json.dump(history, f)

async def main():
    if not ACCOUNT_ID: return

    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except: return

    if not acc or not acc.get('session'):
        print("No session string found.")
        return

    print(f"[{ACCOUNT_ID}] Connecting...")
    # Syntax fixed here (removed extra parenthesis)
    client = TelegramClient(StringSession(acc['session']), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    
    try:
        await client.start()
        print(f"[{ACCOUNT_ID}] Connected! Infinite Loop Engine Active.")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] Login Failed: {e}")
        return

    # INFINITE LOOP STARTS HERE
    while True:
        try:
            try:
                with open('accounts.json', 'r') as f:
                    data = json.load(f)
                current_acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
                channels = current_acc.get('channels', []) if current_acc else []
            except:
                channels = []

            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    latest_msg = messages[0]
                    print(f"[{ACCOUNT_ID}] Starting full cycle to {len(channels)} channels...")
                    
                    for i, channel in enumerate(channels):
                        await send_with_spintax(client, channel, latest_msg)
                        if i < len(channels) - 1:
                            delay = random.randint(MIN_DELAY_BETWEEN_CHANNELS, MAX_DELAY_BETWEEN_CHANNELS)
                            await asyncio.sleep(delay)
                    
                    # Log the exact time it finished this cycle
                    log_history()
                    print(f"[{ACCOUNT_ID}] Cycle finished and logged.")
            else:
                print(f"[{ACCOUNT_ID}] No channels configured.")

            # Wait 10 seconds before restarting
            print(f"[{ACCOUNT_ID}] Restarting in {RESTART_DELAY}s...")
            await asyncio.sleep(RESTART_DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Error: {e}. Restarting in 10s...")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())