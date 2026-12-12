import asyncio
import os
import time
import json
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()

# Read delay from config.json
def get_config():
    if not os.path.exists('config.json'):
        return {"delay": 300}
    with open('config.json', 'r') as f:
        return json.load(f)

async def forward_message(client, target, message_id):
    try:
        await client.forward_messages(entity=target, messages=message_id, from_peer='me')
        print(f"[OK] Sent to {target}")
    except Exception as e:
        print(f"[ERROR] Failed to send to {target}: {e}")

async def main():
    config = get_config()
    delay = config.get('delay', 300)
    
    client = TelegramClient(StringSession(os.getenv('SESSION_STRING')), int(os.getenv('API_ID')), os.getenv('API_HASH'))
    await client.start()
    print(f"🚀 Bot started! Running loop every {delay} seconds...")

    while True:
        try:
            # Fetch the latest delay from config in case you changed it in the UI
            config = get_config()
            delay = config.get('delay', 300)

            # Save the exact time the NEXT message will be sent
            next_run = time.time() + delay
            with open('timer.txt', 'w') as f:
                f.write(str(next_run))

            channels = config.get('channels', [])
            if channels:
                messages = await client.get_messages('me', limit=1)
                if messages:
                    msg_id = messages[0].id
                    print(f"Sending message ID {msg_id} to {len(channels)} channels...")
                    tasks = [forward_message(client, c, msg_id) for c in channels]
                    await asyncio.gather(*tasks)
            else:
                print("No channels configured yet.")

            # Sleep for the configured delay
            await asyncio.sleep(delay)

        except Exception as e:
            print(f"Loop Error: {e}")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(main())