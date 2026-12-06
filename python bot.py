import asyncio
import html
import logging
import os
from deep_translator import GoogleTranslator
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

TRANSLATION_OPTIONS = {
    ("bn", "en"): "🇧🇩 BD ➔ 🇬🇧 English",
    ("bn", "ne"): "🇧🇩 BD ➔ 🇳🇵 Nepali",
    ("auto", "en"): "🌐 Auto ➔ 🇬🇧 English",
    ("auto", "ne"): "🌐 Auto ➔ 🇳🇵 Nepali",
    ("auto", "bn"): "🌐 Auto ➔ 🇧🇩 Bengali",
    ("auto", "hi"): "🌐 Auto ➔ 🇮🇳 Hindi",
}


def get_language_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("🇧🇩 BD ➔ 🇬🇧 English", callback_data="trans:bn:en"),
            InlineKeyboardButton("🇧🇩 BD ➔ 🇳🇵 Nepali", callback_data="trans:bn:ne"),
        ],
        [
            InlineKeyboardButton("🌐 Auto ➔ 🇬🇧 English", callback_data="trans:auto:en"),
            InlineKeyboardButton("🌐 Auto ➔ 🇳🇵 Nepali", callback_data="trans:auto:ne"),
        ],
        [
            InlineKeyboardButton("🌐 Auto ➔ 🇧🇩 Bengali", callback_data="trans:auto:bn"),
            InlineKeyboardButton("🌐 Auto ➔ 🇮🇳 Hindi", callback_data="trans:auto:hi"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def translate_sync(text: str, source_lang: str, target_lang: str) -> str:
    return GoogleTranslator(source=source_lang, target=target_lang).translate(text)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 Namaste! Ma Translator Bot hu.\n\n"
        "Malai kunai pani text pathaunuhos — ma tapailai language choose garne "
        "option dinchhu ani select gareko language ma translate garidinchhu!"
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    await update.message.reply_text(
        "👇 Kun language ma translate garne? Select garnuhos:",
        reply_markup=get_language_keyboard(),
        do_quote=True,
    )


async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if not query.data or not query.data.startswith("trans:"):
        return

    _, src, dest = query.data.split(":")

    original_msg = query.message.reply_to_message
    if not original_msg or not original_msg.text:
        await query.edit_message_text(
            "❌ Original message vetiyena (sayad delete vayo). Kripaya naya text pathaunuhos."
        )
        return

    original_text = original_msg.text
    label = TRANSLATION_OPTIONS.get((src, dest), f"{src.upper()} ➔ {dest.upper()}")

    try:
        translated = await asyncio.to_thread(translate_sync, original_text, src, dest)
        response_text = (
            f"<b>{html.escape(label)}</b>\n\n"
            f"{html.escape(translated)}"
        )

        if len(response_text) > 4096:
            response_text = response_text[:4090] + "..."

        await query.edit_message_text(
            text=response_text,
            parse_mode="HTML",
            reply_markup=get_language_keyboard(),
        )
    except BadRequest as e:
        if "Message is not modified" not in str(e):
            await query.edit_message_text(f"❌ Error: {e}")
    except Exception as e:
        logging.exception("Translation failed")
        await query.edit_message_text(
            f"❌ Translate garda samasya aayo. Pachi feri try garnuhos.\n({e})"
        )


def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN vetiyena! Render ko Environment variable ma set garnuhos.")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(handle_button))

    webhook_base_url = os.getenv("RENDER_EXTERNAL_URL")
    port = int(os.getenv("PORT", "10000"))

    if webhook_base_url:
        full_webhook_url = f"{webhook_base_url.rstrip('/')}/webhook"
        print(f"🤖 Bot webhook mode ma chali raheko chha: {full_webhook_url}")
        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path="webhook",
            webhook_url=full_webhook_url,
        )
    else:
        print("🤖 Bot polling mode ma chali raheko chha...")
        app.run_polling()


if __name__ == "__main__":
    main()
