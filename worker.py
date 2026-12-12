import asyncio
import json
import os
import sys
import time
import random
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

load_dotenv()

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None
TIMER_FILE = f"timer_{ACCOUNT_ID}.txt"
DELAY = 540  # 9 minutes loop (540 seconds)

# ── SAFETY SETTINGS ──────────────────────────────────────────────────────────
MAX_MESSAGES_PER_HOUR = 50
MAX_MESSAGES_PER_DAY = 500
MIN_DELAY_BETWEEN_CHANNELS = 20
MAX_DELAY_BETWEEN_CHANNELS = 40
# ─────────────────────────────────────────────────────────────────────────────

# Invisible characters that won't show up on Telegram
INVISIBLE_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']

message_count_hour = 0
message_count_day = 0
last_hour_reset = time.time()
last_day_reset = time.time()

def reset_counters_if_needed():
    global message_count_hour, message_count_day, last_hour_reset, last_day_reset
    now = time.time()
    if now - last_hour_reset > 3600:
        message_count_hour = 0
        last_hour_reset = now
    if now - last_day_reset > 86400:
        message_count_day = 0
        last_day_reset = now

def can_send():
    reset_counters_if_needed()
    return (message_count_hour < MAX_MESSAGES_PER_HOUR and message_count_day < MAX_MESSAGES_PER_DAY)

def increment_counters():
    global message_count_hour, message_count_day
    message_count_hour += 1
    message_count_day += 1

async def send_with_spintax(client, target, message):
    """Copies the message with an invisible character to bypass spam filters."""
    # Pick a random invisible character
    spintax = random.choice(INVISIBLE_CHARS)
    
    try:
        if message.media:
            # It's a photo or video. Add the invisible char to the caption.
            caption = (message.text or "") + spintax
            await client.send_file(target, message.media, caption=caption)
        else:
            # It's just text. Add the invisible char to the text.
            text = (message.text or "") + spintax
            await client.send_message(target, text)
            
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
        increment_counters()
        return True
    except FloodWaitError as e:
        wait_seconds = e.seconds
        print(f"[{ACCOUNT_ID}] ⚠️ FLOOD WAIT! Sleeping for {wait_seconds} seconds...")
        await asyncio.sleep(wait_seconds)
        return await send_with_spintax(client, target, message) # Retry
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [FAIL] {target}: {e}")
        return False

async def main():
    if not ACCOUNT_ID:
        return

    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except Exception as e:
        print(f"Config Load Error: {e}")
        return

    if not acc or not acc.get('session'):
        print("CRITICAL ERROR: No session string found.")
        return

    print(f"[{ACCOUNT_ID}] Connecting to Telegram...")
    client = TelegramClient(StringSession(acc['session']), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    
    try:
        await client.start()
        print(f"[{ACCOUNT_ID}] Connected! Spintax Engine Active.")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] Login Failed: {e}")
        return

    while True:
        try:
            if not can_send():
                print(f"[{ACCOUNT_ID}] ⏸️ Rate limit reached. Sleeping for 1 hour...")
                await asyncio.sleep(3600)
                continue

            next_run = time.time() + DELAY
            with open(TIMER_FILE, 'w') as f:
                f.write(str(next_run))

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
                    print(f"[{ACCOUNT_ID}] Spintaxing msg {latest_msg.id} to {len(channels)} channels...")
                    
                    for i, channel in enumerate(channels):
                        await send_with_spintax(client, channel, latest_msg)
                        
                        if i < len(channels) - 1:
                            delay = random.randint(MIN_DELAY_BETWEEN_CHANNELS, MAX_DELAY_BETWEEN_CHANNELS)
                            print(f"[{ACCOUNT_ID}] Waiting {delay}s before next channel...")
                            await asyncio.sleep(delay)
            else:
                print(f"[{ACCOUNT_ID}] No channels configured.")

            print(f"[{ACCOUNT_ID}] Waiting {DELAY}s for next loop...")
            await asyncio.sleep(DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())