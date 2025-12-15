# main.py
# MVP backend: FastAPI + aiogram + SQLite
# Запуск: python main.py

import asyncio
import sqlite3
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from aiogram import Bot, Dispatcher
from aiogram.types import Message
import uvicorn
import os

BOT_TOKEN = "8276502731:AAFdlcP5cGGG4RtxtOfer1R9dtvi50pj-4E"
ADMIN_IDS = {7757527255}  # <-- впиши сюда Telegram ID админов
DB = "app.db"

# --- DB ---
conn = sqlite3.connect(DB, check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS pool (id INTEGER PRIMARY KEY, number TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS numbers (id INTEGER PRIMARY KEY, number TEXT, status TEXT, user_id INTEGER)")
conn.commit()

# --- BOT ---
bot = Bot(BOT_TOKEN)
dp = Dispatcher()

# --- FASTAPI ---
app = FastAPI()

class User(BaseModel):
    user_id: int

@app.post("/get-number")
async def get_number(user: User):
    cursor.execute("SELECT id, number FROM pool ORDER BY id LIMIT 1")
    row = cursor.fetchone()
    if not row:
        return {"ok": False, "error": "pool_empty"}

    pid, number = row
    cursor.execute("DELETE FROM pool WHERE id=?", (pid,))
    cursor.execute("INSERT INTO numbers (number, status, user_id) VALUES (?, 'work', ?)", (number, user.user_id))
    conn.commit()
    return {"ok": True, "number": number}

@app.post("/cancel")
async def cancel(user: User):
    cursor.execute("UPDATE numbers SET status='trash' WHERE user_id=? AND status='work'", (user.user_id,))
    conn.commit()
    return {"ok": True}

@app.post("/done")
async def done(user: User):
    cursor.execute("UPDATE numbers SET status='done' WHERE user_id=? AND status='work'", (user.user_id,))
    conn.commit()
    return {"ok": True}

# --- BOT HANDLER ---
@dp.message()
async def admin_add_numbers(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    lines = message.text.splitlines()
    added = 0
    for l in lines:
        num = ''.join(filter(str.isdigit, l))
        if len(num) >= 6:
            cursor.execute("INSERT INTO pool (number) VALUES (?)", (num,))
            added += 1
    conn.commit()
    await message.answer(f"Добавлено номеров: {added}")

# --- RUN ---
async def main():
    asyncio.create_task(dp.start_polling(bot))
    config = uvicorn.Config(app, host="0.0.0.0", port=8000)
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    asyncio.run(main())
