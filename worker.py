import asyncio
import json
import os
import sys
import time
from telethon import TelegramClient
from telethon.sessions import StringSession

ACCOUNT_ID = sys.argv[1] if len(sys.argv) > 1 else None
TIMER_FILE = f"timer_{ACCOUNT_ID}.txt"

def save_timer(next_time):
    try:
        with open(TIMER_FILE, 'w') as f:
            f.write(str(next_time))
    except:
        pass

async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[{ACCOUNT_ID}] [OK] Sent to {target}")
    except Exception as e:
        print(f"[{ACCOUNT_ID}] [ERROR] Failed to send to {target}: {e}")

async def main():
    if not ACCOUNT_ID:
        return

    # Read account config
    try:
        with open('accounts.json', 'r') as f:
            data = json.load(f)
        acc = next((a for a in data['accounts'] if a['id'] == ACCOUNT_ID), None)
    except:
        print("Failed to read accounts.json")
        return

    if not acc:
        return

    session_string = acc['session']
    channels = acc['channels']
    delay = acc['delay']

    if not channels or not session_string:
        print("No channels or session string.")
        return

    client = TelegramClient(StringSession(session_string), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    await client.start()
    print(f"[{ACCOUNT_ID}] Automation Started. Running infinite loop...")

    while True:
        try:
            # Save timer immediately before starting the loop
            save_timer(time.time() + delay)

            # Get latest message
            messages = await client.get_messages('me', limit=1)
            if messages:
                latest_message = messages[0]
                print(f"[{ACCOUNT_ID}] Sending message (ID: {latest_message.id})...")
                
                tasks = [forward_message(client, channel, latest_message.id) for channel in channels]
                await asyncio.gather(*tasks, return_exceptions=True)
            
            # Wait
            await asyncio.sleep(delay)

        except Exception as e:
            print(f"[{ACCOUNT_ID}] Loop Error: {e}")
            await asyncio.sleep(10) # Wait 10 seconds before retrying if it crashes

if __name__ == '__main__':
    asyncio.run(main())