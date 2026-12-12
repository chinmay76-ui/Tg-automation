import asyncio
import json
import os
import sys
import time
from telethon import TelegramClient
from telethon.sessions import StringSession

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None

def save_next_run(next_time):
    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        for acc in data['accounts']:
            if acc['id'] == ACCOUNT_ID:
                acc['next_run'] = next_time
        with open('accounts.json', 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving timer: {e}")

async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [ERROR] Failed to send to {target}: {e}")

async def main():
    if not ACCOUNT_ID:
        return

    with open('accounts.json', 'r') as f:
        data = json.load(f)
    
    acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    if not acc:
        return

    session_string = acc['session']
    channels = acc['channels']
    delay = acc['delay']

    if not channels:
        return

    client = TelegramClient(StringSession(session_string), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    await client.start()
    print(f"[{ACCOUNT_ID}] Automation Started. Running infinite loop...")

    # Save the timer IMMEDIATELY so the website doesn't reset
    save_next_run(time.time() + delay)

    while True:
        try:
            # Save the next run time BEFORE sending the message
            next_run_time = time.time() + delay
            save_next_run(next_run_time)

            messages = await client.get_messages('me', limit=1)
            if messages:
                latest_message = messages[0]
                print(f"[{ACCOUNT_ID}] Sending latest message (ID: {latest_message.id})...")
                
                tasks = [forward_message(client, channel, latest_message.id) for channel in channels]
                await asyncio.gather(*tasks, return_exceptions=True)
                
            await asyncio.sleep(delay)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(delay)

if __name__ == '__main__':
    asyncio.run(main())