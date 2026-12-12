from telethon.sync import TelegramClient
from telethon.sessions import StringSession

API_ID = 37086531  # <-- PUT YOUR API_ID HERE
API_HASH = '33efa833d324e0314447b227ccc2fd0b' # <-- PUT YOUR API_HASH HERE

with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    print("\n\nYOUR SESSION STRING IS BELOW. COPY THIS LONG TEXT:\n")
    print(client.session.save())
    print("\n")