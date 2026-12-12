import asyncio
import json
import os
import sys
import time
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None
TIMER_FILE = f"timer_{ACCOUNT_ID}.txt"
DELAY = 540  # EXACTLY 9 MINUTES (540 seconds)  # EXACTLY 5 MINUTES

async def main():
    if not ACCOUNT_ID:
        return

    # 1. Load Account Data
    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except Exception as e:
        print(f"Config Load Error: {e}")
        return

    if not acc:
        print("Account not found in JSON.")
        return

    # 2. Get Session (Render Env Var takes priority, then UI)
    session_str = os.getenv('SESSION_STRING')
    if not session_str or session_str.strip() == "":
        session_str = acc.get('session', '')
    
    if not session_str:
        print("CRITICAL ERROR: No session string found.")
        return

    print(f"[{ACCOUNT_ID}] Connecting to Telegram...")
    
    # 3. Start Client
    client = TelegramClient(StringSession(session_str), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    try:
        await client.start()
        print(f"[{ACCOUNT_ID}] Connected! Starting loop...")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] Login Failed: {e}")
        return

    # 4. The Infinite 5-Minute Loop
    while True:
        try:
            # Write the EXACT time the next message will be sent
            next_run = time.time() + DELAY
            with open(TIMER_FILE, 'w') as f:
                f.write(str(next_run))

            # Fetch latest channels from JSON
            try:
                with open('accounts.json', 'r') as f:
                    data = json.load(f)
                current_acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
                channels = current_acc.get('channels', []) if current_acc else []
            except:
                channels = []

            # Send the message
            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    msg_id = messages[0].id
                    print(f"[{ACCOUNT_ID}] Forwarding msg {msg_id} to {len(channels)} channels...")
                    
                    for channel in channels:
                        try:
                            await client.forward_messages(entity=channel, messages=msg_id, from_peer='me')
                            print(f"[{ACCOUNT_ID}] OK: {channel}")
                        except Exception as e:
                            print(f"[{ACCOUNT_ID}] FAIL: {channel} -> {e}")
            else:
                print(f"[{ACCOUNT_ID}] No channels configured.")

            # Sleep for 5 minutes
            print(f"[{ACCOUNT_ID}] Waiting 5 minutes...")
            await asyncio.sleep(DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())