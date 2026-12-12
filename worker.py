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
DELAY = 300  # FIXED 5 MINUTES (300 SECONDS)

async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [ERROR] Failed to send to {target}: {e}")

async def main():
    if not ACCOUNT_ID:
        return

    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except:
        print("Failed to load accounts.json")
        return

    if not acc or not acc.get('session'):
        print("No session string found.")
        return

    client = TelegramClient(StringSession(acc['session']), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    await client.start()
    print(f"[{ACCOUNT_ID}] Started. Loop is exactly 5 minutes.")

    while True:
        try:
            # 1. Save the exact time the next message will be sent
            with open(TIMER_FILE, 'w') as f:
                f.write(str(time.time() + DELAY))

            # 2. Reload config to catch any channel changes
            try:
                with open('accounts.json', 'r') as f:
                    data = json.load(f)
                current_acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
                channels = current_acc['channels'] if current_acc else []
            except:
                channels = []

            # 3. Send the message
            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    msg_id = messages[0].id
                    print(f"[{ACCOUNT_ID}] Forwarding message...")
                    tasks = [forward_message(client, c, msg_id) for c in channels]
                    await asyncio.gather(*tasks)
            
            # 4. Wait exactly 5 minutes (300 seconds)
            await asyncio.sleep(DELAY)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(10) # Wait 10s before retrying, don't break the loop

if __name__ == '__main__':
    asyncio.run(main())