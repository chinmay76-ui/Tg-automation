import asyncio
import json
import os
import sys
from telethon import TelegramClient
from telethon.sessions import StringSession

# Get the account ID passed from app.py
ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None

async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [ERROR] Failed to send to {target}: {e}")

async def main():
    if not ACCOUNT_ID:
        print("No account ID provided.")
        return

    # Load accounts
    with open('accounts.json', 'r') as f:
        data = json.load(f)
    
    # Find the specific account for this worker
    acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    if not acc:
        print(f"Account {ACCOUNT_ID} not found.")
        return

    session_string = acc['session']
    channels = acc['channels']
    delay = acc['delay']

    if not channels:
        print(f"[{ACCOUNT_ID}] No channels configured. Exiting.")
        return

    # Start client
    client = TelegramClient(StringSession(session_string), 32055864, '665bc0c1b5fd9e56e58656d34ee31e1e')
    await client.start()
    print(f"[{ACCOUNT_ID}] Automation Started. Running infinite loop...")

    while True:
        try:
            messages = await client.get_messages('me', limit=1)
            if messages:
                latest_message = messages[0]
                print(f"[{ACCOUNT_ID}] Sending latest message (ID: {latest_message.id}) to all channels...")
                
                tasks = [forward_message(client, channel, latest_message.id) for channel in channels]
                await asyncio.gather(*tasks, return_exceptions=True)
                
            await asyncio.sleep(delay)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(delay)

if __name__ == '__main__':
    asyncio.run(main())