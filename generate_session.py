from telethon.sync import TelegramClient
from telethon.sessions import StringSession

API_ID = 32055864  # <-- PUT YOUR API_ID HERE
API_HASH = '665bc0c1b5fd9e56e58656d34ee31e1e' # <-- PUT YOUR API_HASH HERE

with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    print("\n\nYOUR SESSION STRING IS BELOW. COPY THIS LONG TEXT:\n")
    print(client.session.save())
    print("\n")