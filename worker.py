import asyncio
import json
import os
import sys
import time
import random
import datetime
import requests
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError
from telethon.tl.types import MessageEntityCustomEmoji
from telethon.extensions import markdown

load_dotenv()

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None
RESTART_DELAY = 10
MIN_DELAY = 20
MAX_DELAY = 40
INVISIBLE_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']

# 🔑 FIX #1: fallbacks so worker NEVER crashes on missing env
API_ID   = int(os.getenv('API_ID', '34124992'))
API_HASH = os.getenv('API_HASH', '5827145f053835758796a210a0cf4b9f')

UPSTASH_URL   = os.getenv("UPSTASH_URL")
UPSTASH_TOKEN = os.getenv("UPSTASH_TOKEN")
REDIS_KEY     = "tg_accounts_data"
LOCAL_FILE    = "accounts.json"

def get_account_data():
    if UPSTASH_URL and UPSTASH_TOKEN:
        try:
            res = requests.get(
                f"{UPSTASH_URL}/get/{REDIS_KEY}",
                headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"},
                timeout=5
            )
            data = res.json().get("result")
            if data:
                return json.loads(data)
        except Exception as e:
            print(f"[{ACCOUNT_ID}] DB read error: {e}")
    if os.path.exists(LOCAL_FILE):
        try:
            with open(LOCAL_FILE) as f:
                return json.load(f)
        except:
            pass
    return {"accounts": []}


async def send_with_spintax(client, target, message):
    spintax = random.choice(INVISIBLE_CHARS)
    new_text = (message.text or "") + spintax

    custom_emojis = []
    if message.entities:
        for entity in message.entities:
            if isinstance(entity, MessageEntityCustomEmoji):
                custom_emojis.append(entity)

    try:
        if not custom_emojis:
            if message.media:
                await client.send_file(target, message.media, caption=new_text, parse_mode='markdown')
            else:
                await client.send_message(target, new_text, parse_mode='markdown')
        else:
            parsed_text, md_entities = markdown.parse(new_text)
            combined_entities = md_entities + custom_emojis
            if message.media:
                await client.send_file(target, message.media, caption=parsed_text, parse_mode=None, formatting_entities=combined_entities)
            else:
                await client.send_message(target, parsed_text, parse_mode=None, formatting_entities=combined_entities)
        print(f"[{ACCOUNT_ID}] [OK - COPY] Sent to {target}")
        return True
    except FloodWaitError as e:
        await asyncio.sleep(e.seconds)
        return await send_with_spintax(client, target, message)
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [FAIL] {target}: {e}")
        return False


async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK - FORWARD] Forwarded to {target}")
        return True
    except FloodWaitError as e:
        await asyncio.sleep(e.seconds)
        return await forward_message(client, target, message_id)
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [FAIL] {target}: {e}")
        return False


def log_history():
    now_str  = datetime.datetime.now().strftime("%H:%M:%S")
    date_str = datetime.datetime.now().strftime("%d %b")
    history_file = f"history_{ACCOUNT_ID}.json"
    history = []
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                history = json.load(f)
        except:
            pass
    history.insert(0, {"date": date_str, "time": now_str})
    history = history[:10]
    with open(history_file, 'w') as f:
        json.dump(history, f)


async def main():
    if not ACCOUNT_ID:
        print("No ACCOUNT_ID passed")
        return

    print(f"[{ACCOUNT_ID}] Worker starting... (API_ID={API_ID})")

    client = None
    current_session = None

    # 🔑 FIX #2: never exit — always retry the outer loop
    while True:
        try:
            data = get_account_data()
            acc  = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)

            if not acc:
                print(f"[{ACCOUNT_ID}] Account not found, retrying in 10s...")
                await asyncio.sleep(10)
                continue

            session_str = (acc.get('session') or '').strip()
            if not session_str:
                print(f"[{ACCOUNT_ID}] No session set, retrying in 10s...")
                await asyncio.sleep(10)
                continue

            # (Re)connect only if session changed or client is dead
            if client is None or current_session != session_str:
                if client is not None:
                    try:
                        await client.disconnect()
                    except:
                        pass
                print(f"[{ACCOUNT_ID}] Connecting to Telegram...")
                client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
                try:
                    await client.start()
                    current_session = session_str
                    print(f"[{ACCOUNT_ID}] ✅ Connected!")
                except Exception as e:
                    print(f"[{ACCOUNT_ID}] ❌ Login failed: {e}")
                    client = None
                    current_session = None
                    await asyncio.sleep(30)
                    continue

            # Refresh each cycle (picks up channel/mode changes from website)
            data = get_account_data()
            acc  = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
            if not acc:
                await asyncio.sleep(10)
                continue

            channels = acc.get('channels', [])
            mode     = acc.get('mode', 'copy')
            delay    = acc.get('delay', RESTART_DELAY)

            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    latest_msg = messages[0]
                    print(f"[{ACCOUNT_ID}] Cycle → {len(channels)} channel(s), mode={mode}")
                    for i, channel in enumerate(channels):
                        try:
                            if mode == 'forward':
                                await forward_message(client, channel, latest_msg.id)
                            else:
                                await send_with_spintax(client, channel, latest_msg)
                        except Exception as e:
                            print(f"[{ACCOUNT_ID}] Channel {channel} error: {e}")
                        if i < len(channels) - 1:
                            await asyncio.sleep(random.randint(MIN_DELAY, MAX_DELAY))
                    log_history()
                else:
                    print(f"[{ACCOUNT_ID}] No message in Saved Messages ('me')")
            else:
                print(f"[{ACCOUNT_ID}] No channels configured")

            await asyncio.sleep(delay)

        except asyncio.CancelledError:
            raise
        except Exception as e:
            # 🔑 FIX #3: any error → reconnect + retry, never die
            print(f"[{ACCOUNT_ID}] Loop error: {e}. Reconnecting in 10s...")
            try:
                if client:
                    await client.disconnect()
            except:
                pass
            client = None
            current_session = None
            await asyncio.sleep(10)


if __name__ == '__main__':
    asyncio.run(main())