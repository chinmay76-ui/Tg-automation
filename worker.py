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

RESTART_DELAY = 10

# 🛡️ UNIFIED DELAYS (For both Copy and Forward)
MIN_DELAY_BETWEEN_CHANNELS = 20
MAX_DELAY_BETWEEN_CHANNELS = 40

INVISIBLE_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']

# MODE 1: Copy & Paste (No Tag, uses Spintax, Keeps ALL formatting)
async def send_with_spintax(client, target, message):
    spintax = random.choice(INVISIBLE_CHARS)
    new_text = (message.text or "") + spintax
    
    # Extract ONLY the custom emoji data to keep them animated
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
        # parse_mode='markdown' forces Telegram to turn ** into bold text
        if message.media:
            await client.send_file(
                target, 
                message.media, 
                caption=new_text, 
                parse_mode='markdown', 
                formatting_entities=new_entities
            )
        else:
            await client.send_message(
                target, 
                new_text, 
                parse_mode='markdown', 
                formatting_entities=new_entities
            )
            
        print(f"[{ACCOUNT_ID}] [OK - COPY] Sent to {target}")
        return True
    except FloodWaitError as e:
        print(f"[{ACCOUNT_ID}] ⚠️ FLOOD WAIT! Sleeping for {e.seconds} seconds...")
        await asyncio.sleep(e.seconds)
        return await send_with_spintax(client, target, message)
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [FAIL] {target}: {e}")
        return False

# MODE 2: Pure Native Forward (Keeps Tag, Perfect Animations)
async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK - FORWARD] Forwarded to {target}")
        return True
    except FloodWaitError as e:
        print(f"[{ACCOUNT_ID}] ⚠️ FLOOD WAIT! Sleeping for {e.seconds} seconds...")
        await asyncio.sleep(e.seconds)
        return await forward_message(client, target, message_id)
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
            with open(history_file, 'r') as f: history = json.load(f)
        except: pass
    
    history.insert(0, {"date": date_str, "time": now_str})
    history = history[:10]
    
    with open(history_file, 'w') as f: json.dump(history, f)

async def main():
    if not ACCOUNT_ID: return

    try:
        with open('accounts.json', 'r') as f: data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except: return

    if not acc or not acc.get('session'): return

    print(f"[{ACCOUNT_ID}] Connecting...")
    client = TelegramClient(StringSession(acc['session']), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    
    try:
        await client.start()
        print(f"[{ACCOUNT_ID}] Connected!")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] Login Failed: {e}")
        return

    while True:
        try:
            try:
                with open('accounts.json', 'r') as f: data = json.load(f)
                current_acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
                channels = current_acc.get('channels', []) if current_acc else []
                mode = current_acc.get('mode', 'copy') if current_acc else 'copy'
            except:
                channels = []
                mode = 'copy'

            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    latest_msg = messages[0]
                    print(f"[{ACCOUNT_ID}] Starting cycle to {len(channels)} channels (Mode: {mode.upper()})...")
                    
                    for i, channel in enumerate(channels):
                        if mode == 'forward':
                            await forward_message(client, channel, latest_msg.id)
                        else:
                            await send_with_spintax(client, channel, latest_msg)
                            
                        if i < len(channels) - 1:
                            # Unified delay for both modes
                            delay = random.randint(MIN_DELAY_BETWEEN_CHANNELS, MAX_DELAY_BETWEEN_CHANNELS)
                            print(f"[{ACCOUNT_ID}] ⏳ Wait: {delay} seconds before next channel...")
                            await asyncio.sleep(delay)
                    
                    log_history()
                    print(f"[{ACCOUNT_ID}] Cycle finished.")
            else:
                print(f"[{ACCOUNT_ID}] No channels configured.")

            await asyncio.sleep(RESTART_DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Error: {e}. Restarting in 10s...")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())