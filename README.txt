Botir Coins — Telegram bot (virtual-credit demo)

iPhone setup overview:
1. Create a private GitHub repository in Safari.
2. Upload botir_coins_bot.py and requirements.txt.
3. On Render, create a Background Worker from that repository.
4. Build command: pip install -r requirements.txt
5. Start command: python botir_coins_bot.py
6. Add environment variable TELEGRAM_BOT_TOKEN with the token from BotFather.
7. Deploy. Keep the token secret; never put it in code or upload it to GitHub.

This bot uses virtual credits only. It has no real-money deposits or withdrawals.
