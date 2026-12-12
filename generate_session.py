from telethon.sync import TelegramClient
from telethon.sessions import StringSession

API_ID = 36855360  # <-- PUT YOUR API_ID HERE
API_HASH = '944e0d4174f7f766e00d681a2f669bb6' # <-- PUT YOUR API_HASH HERE

with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    print("\n\nYOUR SESSION STRING IS BELOW. COPY THIS LONG TEXT:\n")
    print(client.session.save())
    print("\n")