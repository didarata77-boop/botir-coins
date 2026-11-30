"""
Botir Coins — Telegram slot demo bot
Virtual credits only. No deposits, cash-outs, or real-money wagering.

Setup:
  python -m pip install "python-telegram-bot>=21,<23"
  Set TELEGRAM_BOT_TOKEN in your environment, then:
  python didar_coins_bot.py

For a public bot, run this continuously on a server and keep the token secret.
"""
import os
import random
import sqlite3
from datetime import date
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)

DB_PATH = os.getenv("DIDAR_COINS_DB", "didar_coins.sqlite3")
START_CREDITS = 1000
MIN_BET, MAX_BET, BET_STEP = 10, 100, 10
SYMBOLS = ["🪙", "⚡", "💎", "🍒", "🔔", "👑"]
PAYLINES = 5

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS players(
        user_id INTEGER PRIMARY KEY, username TEXT, credits INTEGER NOT NULL,
        bet INTEGER NOT NULL DEFAULT 10, daily_date TEXT)""")
    conn.commit()
    return conn

def ensure_player(user):
    with db() as conn:
        row = conn.execute("SELECT credits, bet FROM players WHERE user_id=?",
                           (user.id,)).fetchone()
        if row is None:
            conn.execute("INSERT INTO players(user_id, username, credits, bet) VALUES(?,?,?,?)",
                         (user.id, user.username or user.first_name, START_CREDITS, MIN_BET))
            return START_CREDITS, MIN_BET
        conn.execute("UPDATE players SET username=? WHERE user_id=?",
                     (user.username or user.first_name, user.id))
        return row

def keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎰 ÇEVİR", callback_data="spin")],
        [InlineKeyboardButton("➖ Bahis", callback_data="bet_down"),
         InlineKeyboardButton("➕ Bahis", callback_data="bet_up")],
        [InlineKeyboardButton("🎁 Günlük kredi", callback_data="daily"),
         InlineKeyboardButton("👤 Profil", callback_data="profile")],
    ])

def score(reels, bet):
    # Demo payout table: three equal symbols = 10x; adjacent pair = 2x.
    if reels[0] == reels[1] == reels[2]:
        return bet * 10, "Üçlü eşleşme! 10x"
    if reels[0] == reels[1] or reels[1] == reels[2]:
        return bet * 2, "İkili eşleşme! 2x"
    return 0, "Bu turda eşleşme yok."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    credits, bet = ensure_player(update.effective_user)
    await update.message.reply_text(
        "🪙 BOTIR COINS\\nSanal kredili slot demosuna hoş geldin!\\n"
        f"Kredi: {credits} | Bahis: {bet}\\n\\n"
        "🎰 ÇEVİR ile oyna. /help komutuyla yardım al.\\n"
        "Bu bot yalnızca sanal kredi kullanır; gerçek para veya nakit kazanç yoktur.",
        reply_markup=keyboard()
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start — Oyunu aç\\n/balance — Kredi ve bahis\\n/daily — Günlük sanal kredi\\n"
        "/help — Yardım\\n\nBahis 10–100 sanal kredi arasındadır. "
        "Bu demo gerçek para içermez."
    )

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    credits, bet = ensure_player(update.effective_user)
    await update.message.reply_text(f"🪙 Kredi: {credits}\\nBahis: {bet}", reply_markup=keyboard())

async def daily_for(user_id):
    today = date.today().isoformat()
    with db() as conn:
        row = conn.execute("SELECT credits, daily_date FROM players WHERE user_id=?",
                           (user_id,)).fetchone()
        if row[1] == today:
            return row[0], False
        credits = row[0] + 250
        conn.execute("UPDATE players SET credits=?, daily_date=? WHERE user_id=?",
                     (credits, today, user_id))
        return credits, True

async def daily_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ensure_player(update.effective_user)
    credits, claimed = await daily_for(update.effective_user.id)
    await update.message.reply_text(
        f"{'🎁 250 sanal kredi eklendi!' if claimed else 'Bugünkü günlük kredini zaten aldın.'}\\nKredi: {credits}",
        reply_markup=keyboard()
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    credits, bet = ensure_player(user)

    if q.data == "profile":
        await q.edit_message_text(
            f"👤 {user.first_name}\\n🪙 Kredi: {credits}\\n🎯 Bahis: {bet}",
            reply_markup=keyboard())
        return
    if q.data == "daily":
        credits, claimed = await daily_for(user.id)
        await q.edit_message_text(
            f"{'🎁 250 sanal kredi eklendi!' if claimed else 'Bugünkü günlük kredini zaten aldın.'}\\nKredi: {credits}",
            reply_markup=keyboard())
        return
    if q.data in ("bet_down", "bet_up"):
        bet = max(MIN_BET, bet - BET_STEP) if q.data == "bet_down" else min(MAX_BET, bet + BET_STEP)
        with db() as conn:
            conn.execute("UPDATE players SET bet=? WHERE user_id=?", (bet, user.id))
        await q.edit_message_text(f"🪙 Kredi: {credits}\\n🎯 Bahis: {bet}", reply_markup=keyboard())
        return
    if q.data == "spin":
        if credits < bet:
            await q.edit_message_text("Kredin yetersiz. Günlük kredi alabilirsin.", reply_markup=keyboard())
            return
        reels = [random.choice(SYMBOLS) for _ in range(3)]
        prize, message = score(reels, bet)
        credits = credits - bet + prize
        with db() as conn:
            conn.execute("UPDATE players SET credits=? WHERE user_id=?", (credits, user.id))
        await q.edit_message_text(
            f"🎰  {' | '.join(reels)}\\n{message}\\n"
            f"Bahis: {bet} | Kazanç: {prize}\\n🪙 Kredi: {credits}",
            reply_markup=keyboard()
        )

def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN ortam değişkenini ayarla.")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("daily", daily_cmd))
    app.add_handler(CallbackQueryHandler(button))
    app.run_polling()

if __name__ == "__main__":
    main()
