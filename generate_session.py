from telethon.sync import TelegramClient
from telethon.sessions import StringSession

API_ID = 34124992
API_HASH = '5827145f053835758796a210a0cf4b9f'

with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    # This is the crucial step: log in.
    # If it's your first time, you'll be prompted to enter your phone number and the code you receive.
    client.start() 
    
    print("\n\nYOUR SESSION STRING IS BELOW. COPY THIS LONG TEXT:\n")
    print(client.session.save())
    print("\n")