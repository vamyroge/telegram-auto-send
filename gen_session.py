"""Chạy script này 1 lần trên máy cá nhân để lấy chuỗi TG_SESSION."""
import os
from dotenv import load_dotenv
from telethon.sessions import StringSession
from telethon.sync import TelegramClient

load_dotenv()

api_id = int(os.getenv("TG_API_ID") or input("Nhập TG_API_ID: ").strip())
api_hash = (os.getenv("TG_API_HASH") or input("Nhập TG_API_HASH: ").strip())

with TelegramClient(StringSession(), api_id, api_hash) as client:
    print("\n=== COPY CHUỖI BÊN DƯỚI VÀO BIẾN MÔI TRƯỜNG TG_SESSION ===")
    print(client.session.save())
    print("===========================================================")
