from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

BOT_TOKEN = "8587917535:AAElMlswzAOZcJJ4m926TMqXxRwMLa10TEc"
CHANNEL_1 = "@flipkartlooteer"
CHANNEL_2 = "@lodu1234509"

ADMIN_ID = 8456579519  # <-- PUT YOUR TELEGRAM ID HERE

COUPONS = []  
users = {}
admin_state = {}  # To track when admin is adding coupons

def get_coupon_count(referrals):
    if referrals >= 12:
        return 4
    elif referrals >= 9:
        return 3
    elif referrals >= 6:
        return 2
    elif referrals >= 3:
        return 1
    else:
        return 0

# ============ START COMMAND ============

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in users:
        users[user_id] = {"referrals": 0, "verified": False, "used_coupons": 0}

        if context.args:
            try:
                ref_id = int(context.args[0])
                if ref_id != user_id and ref_id in users:
                    users[ref_id]["referrals"] += 1
            except:
                pass

    keyboard = [
        [InlineKeyboardButton("📣 Channel 1", url=f"https://t.me/{CHANNEL_1[1:]}")],
        [InlineKeyboardButton("📣 Channel 2", url=f"https://t.me/{CHANNEL_2[1:]}")],
        [InlineKeyboardButton("✅ Check Verification", callback_data="verify")]
    ]

    await update.message.reply_text(
        "🔒 Join both channels then verify",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ============ VERIFY ============

async def verify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    member1 = await context.bot.get_chat_member(CHANNEL_1, user_id)
    member2 = await context.bot.get_chat_member(CHANNEL_2, user_id)

    if member1.status in ["member", "administrator", "creator"] and \
       member2.status in ["member", "administrator", "creator"]:

        users[user_id]["verified"] = True

        menu = ReplyKeyboardMarkup(
            [["🤝 Refer & Earn", "🎟 Get Coupon"]],
            resize_keyboard=True
        )

        await query.message.reply_text(
            "✅ Verification successful!\n👇 Menu",
            reply_markup=menu
        )
    else:
        await query.message.reply_text("❌ Please join both channels first!")

    await query.answer()

# ============ USER MENU ============

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text == "🤝 Refer & Earn":
        link = f"https://t.me/{context.bot.username}?start={user_id}"
        refs = users[user_id]["referrals"]
        await update.message.reply_text(
            f"👥 Referrals: {refs}\n"
            f"🎯 You can get: {get_coupon_count(refs)} coupons\n\n"
            f"🔗 {link}"
        )

    elif text == "🎟 Get Coupon":
        user = users[user_id]
        refs = user["referrals"]
        eligible = get_coupon_count(refs)
        already_used = user["used_coupons"]

        if eligible == 0:
            await update.message.reply_text("❌ You need at least 3 referrals.")
            return

        remaining = eligible - already_used

        if remaining <= 0:
            await update.message.reply_text("❌ You already claimed all your coupons.")
            return

        if not COUPONS:
            await update.message.reply_text("⚠️ Coupons finished. Ask admin to add more.")
            return

        coupon = COUPONS.pop(0)
        user["used_coupons"] += 1

        await update.message.reply_text(f"🎟 Your Coupon:\n`{coupon}`", parse_mode="Markdown")

# ============ ADMIN PANEL ============

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ You are not admin.")
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Stats", callback_data="admin_stats")],
        [InlineKeyboardButton("➕ Add 100 Coupons", callback_data="add_100")],
        [InlineKeyboardButton("🗑 Clear Coupons", callback_data="clear_coupons")],
        [InlineKeyboardButton("🔙 Close", callback_data="close_admin")]
    ])

    await update.message.reply_text("🛠 **ADMIN PANEL**", reply_markup=keyboard)

async def admin_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    if user_id != ADMIN_ID:
        await query.answer("❌ Not allowed")
        return

    data = query.data

    if data == "admin_stats":
        total_users = len(users)
        total_coupons = len(COUPONS)
        await query.message.reply_text(
            f"📊 **Bot Stats**\n"
            f"👤 Users: {total_users}\n"
            f"🎟 Coupons Left: {total_coupons}"
        )

    elif data == "add_100":
        admin_state[user_id] = "adding_coupons"
        await query.message.reply_text(
            "📥 Send 100 coupons (one per line)."
        )

    elif data == "clear_coupons":
        COUPONS.clear()
        await query.message.reply_text("🗑 All coupons deleted.")

    elif data == "close_admin":
        await query.message.delete()

    await query.answer()

# ============ HANDLE ADMIN COUPON INPUT ============

async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    # If admin is adding coupons
    if user_id in admin_state and admin_state[user_id] == "adding_coupons":
        coupons = text.strip().split("\n")

        if len(coupons) != 100:
            await update.message.reply_text(
                f"❌ You sent {len(coupons)} coupons. Please send exactly 100."
            )
            return

        COUPONS.extend(coupons)
        admin_state.pop(user_id)

        await update.message.reply_text(
            f"✅ Successfully added 100 coupons!\n"
            f"🎟 Total coupons now: {len(COUPONS)}"
        )
        return

    # Otherwise handle normal menu
    await menu_handler(update, context)

# ============ RUN BOT ============

if __name__ == "__main__":
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CallbackQueryHandler(admin_buttons))
    app.add_handler(CallbackQueryHandler(verify, pattern="verify"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))
    app.run_polling()
