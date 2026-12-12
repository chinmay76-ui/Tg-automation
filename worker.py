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
from telethon.tl.types import MessageEntityCustomEmoji

load_dotenv()

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None

# ── SETTINGS ─────────────────────────────────────────────────────────────────
RESTART_DELAY = 10  # Wait 10 seconds before starting the next cycle
MIN_DELAY_BETWEEN_CHANNELS = 20
MAX_DELAY_BETWEEN_CHANNELS = 40
# ─────────────────────────────────────────────────────────────────────────────

INVISIBLE_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']

async def send_with_spintax(client, target, message):
    """Copies text and custom emojis, but ignores Markdown formatting so ** stays visible."""
    spintax = random.choice(INVISIBLE_CHARS)
    new_text = (message.text or "") + spintax
    
    # Extract ONLY the custom emoji data (ignore bold/italic/links)
    new_entities = []
    if message.entities:
        for entity in message.entities:
            if isinstance(entity, MessageEntityCustomEmoji):
                new_entities.append(
                    MessageEntityCustomEmoji(
                        offset=entity.offset,
                        length=entity.length,
                        document_id=entity.document_id
                    )
                )

    try:
        # parse_mode=None ensures raw text (like **) is NOT converted to bold
        if message.media:
            await client.send_file(
                target, 
                message.media, 
                caption=new_text, 
                parse_mode=None, 
                formatting_entities=new_entities
            )
        else:
            await client.send_message(
                target, 
                new_text, 
                parse_mode=None, 
                formatting_entities=new_entities
            )
            
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target} (Formatting preserved)")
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
    now_str = datetime.datetime.now().strftime("%H:%M:%S")
    date_str = datetime.datetime.now().strftime("%d %b")
    history_file = f"history_{ACCOUNT_ID}.json"
    
    history = []
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                history = json.load(f)
        except: pass
    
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
    client = TelegramClient(StringSession(acc['session']), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    
    try:
        await client.start()
        print(f"[{ACCOUNT_ID}] Connected! Infinite Loop Engine Active.")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] Login Failed: {e}")
        return

    # INFINITE LOOP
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
                    
                    log_history()
                    print(f"[{ACCOUNT_ID}] Cycle finished and logged.")
            else:
                print(f"[{ACCOUNT_ID}] No channels configured.")

            print(f"[{ACCOUNT_ID}] Restarting in {RESTART_DELAY}s...")
            await asyncio.sleep(RESTART_DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Error: {e}. Restarting in 10s...")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())