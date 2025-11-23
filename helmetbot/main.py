import logging
import os
from typing import Final, List, Dict, Any

import requests
from telegram import (
    Update,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# -------------------------------------------------
# Logging setup
# -------------------------------------------------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# -------------------------------------------------
# Config
# -------------------------------------------------
TELEGRAM_BOT_TOKEN: Final[str] = os.getenv("TELEGRAM_BOT_TOKEN", "")
API_BASE_URL: Final[str] = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/")

if not TELEGRAM_BOT_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN environment variable not set!")


# -------------------------------------------------
# Helpers
# -------------------------------------------------
def build_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu keyboard with HelmetBot sections."""
    keyboard = [
        [InlineKeyboardButton("📦 Inventory / Orders", callback_data="menu_inventory")],
        [InlineKeyboardButton("💰 Sales", callback_data="menu_sales")],
        [InlineKeyboardButton("💳 Bank / Cash", callback_data="menu_accounts")],
        [InlineKeyboardButton("📊 Reports", callback_data="menu_reports")],
        [InlineKeyboardButton("🤖 AI Assistant", callback_data="menu_ai")],
    ]
    return InlineKeyboardMarkup(keyboard)


def build_back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅ Main Menu", callback_data="menu_main")]]
    )


def api_get(path: str) -> List[Dict[str, Any]]:
    """
    Simple GET helper for Django API.

    path: e.g. "batches/?status=ORDERED"
    Returns a list (handles both plain list and DRF paginated {"results": [...]})
    """
    url = API_BASE_URL.rstrip("/") + "/" + path.lstrip("/")
    logger.info("Calling API GET %s", url)
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        logger.error("Error calling API: %s", e)
        return []

    try:
        data = resp.json()
    except Exception as e:
        logger.error("Error decoding JSON from API: %s", e)
        return []

    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return []


def format_ordered_batches(batches: List[Dict[str, Any]]) -> str:
    """
    Format ORDERED batches using 2-row card style:

    QTY | Product | ORDER ID
     3  | Matte Black | 2025_01
    Status: ORDERED (Sharoou)
    """
    if not batches:
        return "✅ No ORDERED items right now."

    lines: List[str] = []
    for b in batches:
        qty = b.get("quantity", 0)
        product = b.get("product", {}).get("name") or b.get("product", {}).get("prefix") or "Unknown"
        order_id = b.get("order_id") or "-"
        status = b.get("status", "ORDERED")
        delivery_name = b.get("delivery_name") or ""

        lines.append("QTY | Product | ORDER ID")
        lines.append(f" {qty}  | {product} | {order_id}")
        if delivery_name:
            lines.append(f"Status: {status} ({delivery_name})")
        else:
            lines.append(f"Status: {status}")
        lines.append("")  # blank line between cards

    return "\n".join(lines).strip()


# -------------------------------------------------
# Handlers
# -------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user = update.effective_user
    logger.info("Received /start from user_id=%s username=%s", user.id, user.username)

    text = (
        "👋 *Welcome to HelmetBot!*\n\n"
        "Use the menu below to manage:\n"
        "- Helmet inventory & orders\n"
        "- Sales & profit\n"
        "- Bank / cash\n"
        "- Reporting\n"
        "- AI assistant\n"
    )

    if update.message:
        await update.message.reply_text(
            text,
            reply_markup=build_main_menu_keyboard(),
            parse_mode="Markdown",
        )
    else:
        await update.effective_chat.send_message(
            text,
            reply_markup=build_main_menu_keyboard(),
            parse_mode="Markdown",
        )


async def show_inventory_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Inventory / Orders main screen:
    - Fetch ORDERED batches from API
    - Show as cards
    """
    query = update.callback_query
    await query.answer()

    logger.info("Inventory menu clicked by user %s", query.from_user.id)

    batches = api_get("batches/?status=ORDERED")
    text = "📦 *Ordered Items*\n\n" + format_ordered_batches(batches)

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=build_back_to_menu_keyboard(),
    )


async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle main menu button presses (inventory, sales, etc)."""
    query = update.callback_query
    await query.answer()

    data = query.data
    logger.info("Callback from user %s: %s", query.from_user.id, data)

    if data == "menu_inventory":
        await show_inventory_orders(update, context)
        return

    if data == "menu_main":
        # go back to main menu
        await query.edit_message_text(
            "🏠 *Main Menu*",
            parse_mode="Markdown",
            reply_markup=build_main_menu_keyboard(),
        )
        return

    # Placeholder responses for other menus (we'll wire them later)
    if data == "menu_sales":
        text = "💰 *Sales*\n\nThis will later let you record helmet sales."
    elif data == "menu_accounts":
        text = "💳 *Bank / Cash*\n\nThis will later show balances and allow expenses/income."
    elif data == "menu_reports":
        text = "📊 *Reports*\n\nThis will later show daily/weekly summaries."
    elif data == "menu_ai":
        text = "🤖 *AI Assistant*\n\nThis will later answer questions and generate captions."
    else:
        text = "Unknown option."

    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=build_main_menu_keyboard(),
    )


# -------------------------------------------------
# Main entry
# -------------------------------------------------
def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set. Please export it before running the bot.")

    logger.info("HelmetBot is starting with API_BASE_URL=%s", API_BASE_URL)

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))

    # All callback buttons handled here
    app.add_handler(CallbackQueryHandler(handle_menu))

    # Run the bot
    app.run_polling()


if __name__ == "__main__":
    main()
