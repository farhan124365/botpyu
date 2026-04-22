"""
====================================================
  TELEGRAM AUTO-REPLY BOT with AI PHOTO READING
  Same features as your Dashboard JSX
====================================================

SETUP:
1. pip install python-telegram-bot anthropic
2. Set environment variables:
   - BOT_TOKEN  → your Telegram bot token
   - ANTHROPIC_API_KEY → your Claude API key (for AI photo reading)
3. python telegram_bot.py

FREE HOSTING: Railway.app or Render.com
"""

import os
import logging
import anthropic
import base64
import tempfile

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ─── LOGGING ────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── TOKENS (set as environment variables on hosting platform) ───────────────
BOT_TOKEN       = os.environ.get("BOT_TOKEN", "")          # Telegram bot token
ANTHROPIC_KEY   = os.environ.get("ANTHROPIC_API_KEY", "")  # Claude API key

# ─── AUTO-REPLY RULES (same as your dashboard) ───────────────────────────────
# Format: { "trigger": ("reply text", "optional image path or None") }
# trigger is always lowercase — user message is lowercased before matching

RULES = {
    "hi": (
        "👋 Welcome! Thanks for reaching out.\n\n"
        "Type 'plan a', 'plan b' or 'price' to explore our plans.",
        None  # no image
    ),
    "plan a": (
        "📦 *Plan A Details*\n\n"
        "✅ Feature 1\n"
        "✅ Feature 2\n"
        "✅ Feature 3\n\n"
        "💰 Price: ₹499/month\n\n"
        "Scan the QR code below to pay 👇",
        None  # replace None with "images/qr_plan_a.png" if you have the image
    ),
    "plan b": (
        "📦 *Plan B Details*\n\n"
        "✅ Feature 1\n"
        "✅ Feature 2\n"
        "✅ Feature 3\n"
        "✅ Feature 4\n\n"
        "💰 Price: ₹999/month\n\n"
        "Scan the QR code below to pay 👇",
        None  # replace with image path if needed
    ),
    "price": (
        "💰 *Our Plans:*\n\n"
        "🔹 Plan A — ₹499/month\n"
        "🔹 Plan B — ₹999/month\n"
        "🔹 Plan C — ₹1499/month\n\n"
        "Type a plan name for full details!",
        None
    ),
}

# AI photo reading instruction (same as dashboard default)
AI_PHOTO_PROMPT = (
    "Read all text and information in this photo and generate "
    "a helpful customer support reply based on its content."
)

# ─── /start COMMAND ──────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hello! I'm your auto-reply bot.\n\n"
        "Try typing: hi, plan a, plan b, price\n\n"
        "You can also *send me a photo* and I'll read it using AI! 🤖",
        parse_mode="Markdown",
    )

# ─── TEXT MESSAGE HANDLER ────────────────────────────────────────────────────
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_msg = update.message.text.strip().lower()
    logger.info(f"User [{update.effective_user.id}] sent: {user_msg}")

    if user_msg in RULES:
        reply_text, image_path = RULES[user_msg]

        if image_path and os.path.exists(image_path):
            # Send image + caption
            with open(image_path, "rb") as img:
                await update.message.reply_photo(
                    photo=img,
                    caption=reply_text,
                    parse_mode="Markdown",
                )
        else:
            await update.message.reply_text(reply_text, parse_mode="Markdown")

        logger.info(f"Bot replied with rule: '{user_msg}'")
    else:
        await update.message.reply_text(
            "🤔 Sorry, I didn't understand that.\n\n"
            "Try: hi, plan a, plan b, price\n"
            "Or send me a photo and I'll read it with AI! 📸"
        )
        logger.info(f"No rule matched for: '{user_msg}'")

# ─── PHOTO MESSAGE HANDLER (AI Photo Reading) ────────────────────────────────
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not ANTHROPIC_KEY:
        await update.message.reply_text(
            "❌ AI photo reading is not configured.\n"
            "Please set the ANTHROPIC_API_KEY environment variable."
        )
        return

    logger.info(f"User [{update.effective_user.id}] sent a photo — starting AI analysis...")
    await update.message.reply_text("⏳ Reading your photo with AI... please wait!")

    try:
        # Download the highest-res photo
        photo_file = await update.message.photo[-1].get_file()

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp_path = tmp.name

        await photo_file.download_to_drive(tmp_path)

        # Read & base64 encode
        with open(tmp_path, "rb") as f:
            image_data = base64.standard_b64encode(f.read()).decode("utf-8")

        os.unlink(tmp_path)  # clean up temp file

        # Call Claude API
        client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": AI_PHOTO_PROMPT,
                        },
                    ],
                }
            ],
        )

        ai_reply = message.content[0].text
        await update.message.reply_text(f"🤖 *AI Reply:*\n\n{ai_reply}", parse_mode="Markdown")
        logger.info("AI photo analysis complete.")

    except Exception as e:
        logger.error(f"AI photo analysis failed: {e}")
        await update.message.reply_text(f"❌ AI analysis failed: {str(e)}")

# ─── MAIN ────────────────────────────────────────────────────────────────────
def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is not set!")

    logger.info("🤖 Bot starting...")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("✅ Bot is running! Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
