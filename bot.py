import requests
import logging
import jdatetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# 🔧 🔑 توکن ربات خود را اینجا قرار دهید
TOKEN = "8252892459:AAFi7Mtxpo0bWpx4ndtnYLmnqnQSsp90eHg"
OWNER_USERNAME = "@adell2"
SUPPORT_CHANNEL = "https://t.me/shekhareAirdrop"  # لینک مستقیم کانال

# 🗂️ دیکشنری جامع ارزها (فارسی به انگلیسی)
CRYPTO_LIST = {
    'تتر': 'tether', 'tether': 'tether', 'usdt': 'tether',
    'بیت کوین': 'bitcoin', 'بیتکوین': 'bitcoin', 'btc': 'bitcoin', 'bitcoin': 'bitcoin',
    'دلار': 'dollar', 'dollar': 'dollar', 'دار': 'dollar',
    # 👆 برای مثال فقط چند تا گذاشتم؛ بقیه لیست خودت هم می‌تونه بمونه
}

# 📊 برای محاسبه تغییرات قبلی
PREV_PRICES = {}

def get_ir_prices():
    """قیمت تتر و دلار را از نوبیتکس دریافت میکند"""
    try:
        url = "https://api.nobitex.ir/v2/orderbook/USDT/IRT"
        response = requests.get(url)
        data = response.json()
        
        if data['status'] == 'ok':
            usdt_bid = float(data['bids'][0][0])  
            usdt_ask = float(data['asks'][0][0])  
            usdt_price = (usdt_bid + usdt_ask) / 2  
            usd_price = usdt_price * 1.02  
            return usdt_price, usd_price
    except:
        return None, None

def get_crypto_usd(coin_id):
    """قیمت ارز به دلار از CoinGecko"""
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        r = requests.get(url).json()
        return float(r[coin_id]['usd'])
    except:
        return None

def get_persian_datetime():
    now = jdatetime.datetime.now()
    return now.strftime("%Y/%m/%d | %H:%M:%S")

def build_inline_keyboard(bot_username):
    """ساخت دکمه‌های شیشه‌ای"""
    add_to_group = InlineKeyboardButton("➕ اضافه کردن به گروه", url=f"https://t.me/{bot_username}?startgroup=true")
    support = InlineKeyboardButton("💎 کانال پشتیبانی", url=SUPPORT_CHANNEL)
    keyboard = InlineKeyboardMarkup([[add_to_group], [support]])
    return keyboard

def format_trend(symbol, new_price):
    """بر اساس قیمت قبلی، روند و درصد تغییر رو می‌سازه"""
    old_price = PREV_PRICES.get(symbol)
    PREV_PRICES[symbol] = new_price  # به‌روزرسانی برای دفعات بعد

    if old_price is None:
        return "", ""

    diff = new_price - old_price
    percent = (diff / old_price) * 100 if old_price != 0 else 0

    if diff > 0:
        line = "📈 ╰─▁▂▃▅▆▇🟩"
        change = f"🟢 +{percent:.2f}%"
    elif diff < 0:
        line = "📉 ╰─▁▂▄▅▆▇🟥"
        change = f"🔴 {percent:.2f}%"
    else:
        line = "〰️ بدون تغییر"
        change = ""

    return line, change

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text.strip().lower()
    coin_id = CRYPTO_LIST.get(user_text)
    bot_username = (await context.bot.get_me()).username

    if not coin_id:
        await update.message.reply_text(
            "❌ ارز مورد نظر پیدا نشد!\n\n"
            "✅ نام ارز را به فارسی یا انگلیسی وارد کنید.\n"
            "✅ مثال: تتر، بیت کوین، usdt"
        )
        return

    # 🟡 حالت دلار
    if coin_id == "dollar":
        usdt_price, usd_price = get_ir_prices()
        if not usd_price:
            await update.message.reply_text("❌ خطا در دریافت قیمت دلار")
            return

        line, change = format_trend("usd", usd_price)
        msg = f"💵 1.00 USD = {usd_price:,.0f} تومان\n{line}  {change}\n\n{get_persian_datetime()}"
        await update.message.reply_text(msg, reply_markup=build_inline_keyboard(bot_username))
        return

    # 🟡 حالت تتر
    if coin_id == "tether":
        usdt_price, _ = get_ir_prices()
        if not usdt_price:
            await update.message.reply_text("❌ خطا در دریافت قیمت تتر")
            return

        line, change = format_trend("usdt", usdt_price)
        msg = f"💰 1.00 USDT = {usdt_price:,.0f} تومان\n{line}  {change}\n\n{get_persian_datetime()}"
        await update.message.reply_text(msg, reply_markup=build_inline_keyboard(bot_username))
        return

    # 🟡 حالت سایر ارزها
    price_usd = get_crypto_usd(coin_id)
    usdt_price, _ = get_ir_prices()
    if not price_usd or not usdt_price:
        await update.message.reply_text("❌ خطا در دریافت قیمت")
        return

    price_toman = price_usd * usdt_price
    line, change = format_trend(coin_id, price_toman)
    msg = f"💰 {user_text} = {price_toman:,.0f} تومان\n${price_usd:,.4f}\n{line}  {change}\n\n{get_persian_datetime()}"
    await update.message.reply_text(msg, reply_markup=build_inline_keyboard(bot_username))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 به ربات قیمت لحظه‌ای ارز خوش اومدی!\n\n"
        "✅ نام ارز رو بنویس (مثلاً: تتر، بیت کوین، دلار)\n"
        "✅ ربات قیمت و روند رو برات می‌فرسته 📊"
    )

def main():
    print("🚀 در حال راه‌اندازی ربات...")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
