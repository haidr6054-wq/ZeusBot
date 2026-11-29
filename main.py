import os
import threading
import telebot
import pymongo
import random
import string
import dns.resolver
from datetime import datetime
from bson.objectid import ObjectId
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from flask import Flask, request, jsonify

dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
dns.resolver.default_resolver.nameservers = ['8.8.8.8', '1.1.1.1']

TOKEN = '9012919309:AAHqSb1QYGlhP_XGMP1QuaUbq1dNptv6d6g'
ADMIN_ID = 8671779120
WEBAPP_URL = 'https://zeus-slot-project.vercel.app/index.html'
SUPPORT_USER = '@ZeusOfficialGames_support'
MONGO_URI = "mongodb+srv://zeus_admin:ZeusPassword123@cluster0.bradmb2.mongodb.net/?retryWrites=true&w=majority"

bot = telebot.TeleBot(TOKEN)
client = pymongo.MongoClient(MONGO_URI, tlsAllowInvalidCertificates=True)
db = client['zeus_db']
users_col = db['users']
tx_col = db['transactions']
codes_col = db['gift_codes']
req_col = db['requests']
settings_col = db['settings']

def get_user(user_id):
    return users_col.find_one({"user_id": user_id})

def add_transaction(user_id, t_type, amount):
    tx_col.insert_one({"user_id": user_id, "type": t_type, "amount": amount, "date": datetime.now().strftime("%Y-%m-%d %H:%M")})

def generate_ref_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

if not settings_col.find_one({"key": "offers"}):
    settings_col.insert_one({"key": "offers", "value": "لا توجد عروض حالياً. ترقبوا العروض القادمة! 🌟"})

def main_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔥 الألعاب", callback_data="games"))
    markup.add(InlineKeyboardButton("📥 سحب رصيد من البوت", callback_data="withdraw_menu"), InlineKeyboardButton("💰 شحن رصيد في البوت", callback_data="deposit_menu"))
    markup.add(InlineKeyboardButton("🎁 اهداء رصيد", callback_data="gift_bal"), InlineKeyboardButton("🎁 كود هدية", callback_data="gift_code"))
    markup.add(InlineKeyboardButton("🎰 عجلة الحظ", callback_data="wheel"))
    markup.add(InlineKeyboardButton("📩 تواصل مع الدعم", url=f"https://t.me/{SUPPORT_USER.replace('@', '')}"))
    markup.add(InlineKeyboardButton("🔄 السجل", callback_data="history"), InlineKeyboardButton("💰 الاحالات", callback_data="ref"))
    markup.add(InlineKeyboardButton("🌟 العروض", callback_data="offers"))
    return markup

def history_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📥 سجل عمليات الإيداع", callback_data="dep_history"))
    markup.add(InlineKeyboardButton("💸 سجل عمليات السحب", callback_data="wd_history"))
    markup.add(InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu"))
    return markup

def games_menu(user_id, balance):
    url = f"{WEBAPP_URL}?user_id={user_id}&balance={balance}"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 دخول الى الالعاب", web_app=WebAppInfo(url=url)))
    markup.add(InlineKeyboardButton("💰 شحن رصيد الألعاب", callback_data="dep_games"), InlineKeyboardButton("📥 سحب رصيد الألعاب", callback_data="wd_games"))
    markup.add(InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu"))
    return markup

def deposit_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("شام كاش 💚", callback_data="dep_sham"))
    markup.add(InlineKeyboardButton("USDT TRC20 💛", callback_data="dep_usdt_trc"), InlineKeyboardButton("USDT BEP20 🧡", callback_data="dep_usdt_bep"))
    markup.add(InlineKeyboardButton("محفظة Cwallet 💙", callback_data="dep_cwallet"))
    markup.add(InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu"))
    return markup

def withdraw_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("شام كاش 💚", callback_data="wd_sham"))
    markup.add(InlineKeyboardButton("USDT TRC20 💛", callback_data="wd_usdt_trc"), InlineKeyboardButton("USDT BEP20 🧡", callback_data="wd_usdt_bep"))
    markup.add(InlineKeyboardButton("محفظة Cwallet 💙", callback_data="wd_cwallet"))
    markup.add(InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu"))
    return markup

def admin_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📊 الإحصائيات", callback_data="adm_stats"))
    markup.add(InlineKeyboardButton("طلبات الشحن/السحب المعلقة 💸", callback_data="adm_requests"))
    markup.add(InlineKeyboardButton("🎁 توليد كود هدية", callback_data="adm_gen_code"))
    markup.add(InlineKeyboardButton("📢 رسالة جماعية", callback_data="adm_broadcast"))
    markup.add(InlineKeyboardButton("📝 تعديل العروض", callback_data="adm_edit_offers"))
    markup.add(InlineKeyboardButton("🔙 القائمة", callback_data="main_menu"))
    return markup
    @bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    args = message.text.split()
    user = get_user(user_id)
    if user:
        bot.reply_to(message, "أهلا بك مجددا في بوت ZeusGames! 🎰\n\nاختر من القائمة:", reply_markup=main_menu())
    else:
        ref_by = None
        if len(args) > 1:
            ref_code = args[1]
            referrer = users_col.find_one({"ref_code": ref_code})
            if referrer:
                ref_by = referrer['user_id']
                users_col.update_one({"user_id": ref_by}, {"$inc": {"balance": 5}})
                add_transaction(ref_by, "بونص إحالة", 5)
                try: bot.send_message(ref_by, "🎉 مبروك! تم تسجيل شخص من خلال رابطك وحصلت على 5 ل.س رصيد أساسي.")
                except: pass
        msg = bot.send_message(message.chat.id, "مرحباً بك! لحماية حسابك والحصول على البونص الترحيبي (50 ل.س)، يرجى مشاركة رقم هاتفك:", reply_markup=ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True).add(KeyboardButton("مشاركة رقم الهاتف 📱", request_contact=True)))
        bot.register_next_step_handler(msg, lambda m: handle_contact(m, ref_by))

def handle_contact(message, ref_by):
    if message.contact is not None:
        user_id = message.from_user.id
        phone = message.contact.phone_number
        bot.send_message(message.chat.id, "جاري التحقق...", reply_markup=ReplyKeyboardRemove())
        if get_user(user_id):
            bot.send_message(message.chat.id, "أنت مسجل مسبقاً!", reply_markup=main_menu())
            return
        if users_col.find_one({"phone": phone}):
            bot.send_message(message.chat.id, "هذا الرقم مسجل مسبقاً في البوت!", reply_markup=main_menu())
            return
        ref_code = generate_ref_code()
        users_col.insert_one({"user_id": user_id, "phone": phone, "balance": 0, "game_balance": 50, "ref_code": ref_code, "ref_by": ref_by, "is_banned": 0})
        add_transaction(user_id, "بونص ترحيبي", 50)
        bot.send_message(message.chat.id, "تم تسجيل حسابك بنجاح! 🎉\nحصلت على 50 ل.س رصيد ألعاب كبونص ترحيبي.", reply_markup=main_menu())
    else:
        bot.send_message(message.chat.id, "الرجاء مشاركة رقم الهاتف بالضغط على الزر.", reply_markup=main_menu())

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id == ADMIN_ID:
        bot.send_message(message.chat.id, "أهلا بك في لوحة تحكم الإدارة 👑", reply_markup=admin_menu())
    else:
        bot.send_message(message.chat.id, "غير مصرح لك ❌")

@bot.callback_query_handler(func=lambda call: True)
def handle_query(call):
    bot.answer_callback_query(call.id) 
    user_id = call.from_user.id
    user = get_user(user_id)
    if not user and call.data not in ["main_menu"]:
        bot.answer_callback_query(call.id, "الرجاء كتابة /start أولاً", show_alert=True)
        return

    if call.data == "games":
        text = f"🎮 قائمة الألعاب:\n\nالرصيد الأساسي: {user['balance']} ل.س\nرصيد الألعاب: {user['game_balance']} ل.س\n\nاختر من القائمة:"
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=text, reply_markup=games_menu(user_id, user['game_balance']))
    elif call.data == "dep_games":
        msg = bot.send_message(call.message.chat.id, "أدخل المبلغ الذي تريد تحويله من (الرصيد الأساسي) إلى (رصيد الألعاب):")
        bot.register_next_step_handler(msg, process_transfer_to_games)
    elif call.data == "wd_games":
        msg = bot.send_message(call.message.chat.id, "أدخل المبلغ الذي تريد تحويله من (رصيد الألعاب) إلى (الرصيد الأساسي):")
        bot.register_next_step_handler(msg, process_transfer_to_main)
    elif call.data == "history":
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="🔄 يرجى اختيار نوع السجل:", reply_markup=history_menu())
    elif call.data == "dep_history":
        trans = list(tx_col.find({"user_id": user_id, "type": {"$regex": "شحن"}}).sort("_id", -1).limit(10))
        if not trans:
            bot.send_message(call.message.chat.id, "لا يوجد سجل إيداع بعد.", reply_markup=history_menu())
        else:
            text = "📥 آخر 10 عمليات إيداع:\n\n"
            for t in trans: text += f"▪️ {t['type']}: {t['amount']} ل.س ({t['date']})\n"
            bot.send_message(call.message.chat.id, text, reply_markup=history_menu())
    elif call.data == "wd_history":
        trans = list(tx_col.find({"user_id": user_id, "type": {"$regex": "سحب"}}).sort("_id", -1).limit(10))
        if not trans:
            bot.send_message(call.message.chat.id, "لا يوجد سجل سحب بعد.", reply_markup=history_menu())
        else:
            text = "💸 آخر 10 عمليات سحب:\n\n"
            for t in trans: text += f"▪️ {t['type']}: {t['amount']} ل.س ({t['date']})\n"
            bot.send_message(call.message.chat.id, text, reply_markup=history_menu())
    elif call.data == "deposit_menu":
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="💳 اختر طريقة الشحن:", reply_markup=deposit_menu())
    elif call.data.startswith("dep_"):
        method = call.data.replace("dep_", "")
        addresses = {"sham": "شام كاش:\n7384402d8a9305994705b2111c186c3f", "usdt_trc": "USDT TRC20:\nTLVyZdAfWYbg8BZqifajRyKGgDsh7MJ3JU", "usdt_bep": "USDT BEP20:\n0x7382ef4acbe08aa78284c112e9b03186a1dd5cf2", "cwallet": "Cwallet:\n49513996"}
        limit = "50 ليرة سورية جديدة" if method == "sham" else "2 $ \n(لا ترسل مبلغ أقل والا ستفقد القدرة على استعادته)"
        text = f"أرسل المبلغ إلى العنوان التالي:\n\n{addresses[method]}\n\n🔴 من فضلك لا تقم بإخفاء هوية الحساب. 🔴\n\n⚠️ الحد الأدنى للإيداع: {limit}\n\nللمساعدة: {SUPPORT_USER}\n\n⬇️ بعد التحويل، أرسل المبلغ المراد إيداعه (أرقام فقط):"
        msg = bot.send_message(call.message.chat.id, text)
        bot.register_next_step_handler(msg, process_deposit_amount, method)
    elif call.data == "withdraw_menu":
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="📥 اختر طريقة السحب:", reply_markup=withdraw_menu())
    elif call.data.startswith("wd_"):
        method = call.data.replace("wd_", "")
        limit = "500 ليرة سورية جديدة" if method == "sham" else "10 $"
        text = f"أرسل عنوان/رابط الاستقبال الخاص بك عبر هذه الطريقة:\n\n(لضمان الأمان ومنع الاحتيال، يرجى أن يتطابق عنوان السحب مع عنوان الإيداع)\n\n⚠️ الحد الأدنى للسحب: {limit}\n\nللمساعدة: {SUPPORT_USER}"
        msg = bot.send_message(call.message.chat.id, text)
        bot.register_next_step_handler(msg, process_withdraw_address, method)
    elif call.data == "gift_code":
        msg = bot.send_message(call.message.chat.id, "أدخل كود الهدية:")
        bot.register_next_step_handler(msg, process_gift_code)
    elif call.data == "gift_bal":
        msg = bot.send_message(call.message.chat.id, "أدخل آي دي (ID) الشخص اللي بدك تهديه:")
        bot.register_next_step_handler(msg, process_gift_user)
    elif call.data == "wheel":
        if user['game_balance'] < 10:
            bot.answer_callback_query(call.id, "تحتاج 10 ل.س من رصيد الألعاب للعب!", show_alert=True)
            return
        prize = random.choice([0, 0, 5, 10, 20, 50])
        users_col.update_one({"user_id": user_id}, {"$inc": {"game_balance": (prize - 10)}})
        add_transaction(user_id, "عجلة الحظ", prize - 10)
        if prize > 0: bot.answer_callback_query(call.id, f"🎉 مبروك! ربحت {prize} ل.س في رصيد الألعاب.", show_alert=True)
        else: bot.answer_callback_query(call.id, "😢 للأسف، لم تربح هذه المرة.", show_alert=True)
    elif call.data == "ref":
        ref_link = f"https://t.me/{bot.get_me().username}?start={user['ref_code']}"
        bot.send_message(call.message.chat.id, f"🔗 رابط الإحالة الخاص بك:\n{ref_link}\n\nشارك الرابط واحصل على 5 ل.س لكل شخص يسجل من خلالك!")
    elif call.data == "offers":
        offers = settings_col.find_one({"key": "offers"})['value']
        bot.send_message(call.message.chat.id, f"🌟 العروض الحالية:\n\n{offers}")
    elif call.data == "main_menu":
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="أهلا بك في بوت ZeusGames! 🎰\n\nاختر من القائمة:", reply_markup=main_menu())
    elif call.data.startswith("adm_"):
        if user_id != ADMIN_ID: return
        if call.data == "adm_stats":
            total_users = users_col.count_documents({})
            bot.send_message(call.message.chat.id, f"📊 إحصائيات:\n\n👤 عدد المستخدمين: {total_users}")
        elif call.data == "adm_gen_code":
            msg = bot.send_message(call.message.chat.id, "أدخل: (المبلغ) (عدد الاستخدامات)\nمثال: 100 10")
            bot.register_next_step_handler(msg, process_admin_gen_code)
        elif call.data == "adm_broadcast":
            msg = bot.send_message(call.message.chat.id, "أدخل الرسالة التي تريد إرسالها للجميع:")
            bot.register_next_step_handler(msg, process_admin_broadcast)
        elif call.data == "adm_edit_offers":
            msg = bot.send_message(call.message.chat.id, "أدخل نص العروض الجديد:")
            bot.register_next_step_handler(msg, process_admin_edit_offers)
        elif call.data == "adm_requests":
            reqs = list(req_col.find({"status": "pending"}))
            if not reqs: bot.send_message(call.message.chat.id, "لا توجد طلبات معلقة.")
            for r in reqs:
                text = f"🆔 رقم الطلب: {r['_id']}\n👤 المستخدم: {r['user_id']}\n📝 النوع: {r['type']}\n💳 الطريقة: {r['method']}\n💵 المبلغ: {r['amount']}\n📄 التفاصيل: {r['details']}"
                markup = InlineKeyboardMarkup().add(InlineKeyboardButton("✅ موافقة", callback_data=f"approve_{r['_id']}"), InlineKeyboardButton("❌ رفض", callback_data=f"reject_{r['_id']}"))
                bot.send_message(call.message.chat.id, text, reply_markup=markup)
    elif call.data.startswith("approve_") or call.data.startswith("reject_"):
        if user_id != ADMIN_ID: return
        req_id = call.data.split("_")[1]
        action = call.data.split("_")[0]
        req = req_col.find_one({"_id": ObjectId(req_id)})
        if action == "approve":
            if req['type'] == "شحن":
                users_col.update_one({"user_id": req['user_id']}, {"$inc": {"balance": req['amount']}})
                add_transaction(req['user_id'], "شحن معتمد", req['amount'])
                try: bot.send_message(req['user_id'], f"✅ تمت الموافقة على طلب الشحن بقيمة {req['amount']} ل.س.")
                except: pass
            elif req['type'] == "سحب":
                add_transaction(req['user_id'], "سحب معتمد", req['amount'])
                try: bot.send_message(req['user_id'], f"✅ تمت الموافقة على طلب السحب بقيمة {req['amount']} ل.س.")
                except: pass
            req_col.update_one({"_id": ObjectId(req_id)}, {"$set": {"status": "approved"}})
            bot.edit_message_text("✅ تمت الموافقة.", chat_id=call.message.chat.id, message_id=call.message.message_id)
        else:
            if req['type'] == "سحب":
                users_col.update_one({"user_id": req['user_id']}, {"$inc": {"balance": req['amount']}})
                try: bot.send_message(req['user_id'], f"❌ تم رفض طلب السحب، تم إرجاع {req['amount']} ل.س لرصيدك.")
                except: pass
            elif req['type'] == "شحن":
                try: bot.send_message(req['user_id'], f"❌ تم رفض طلب الشحن.")
                except: pass
            req_col.update_one({"_id": ObjectId(req_id)}, {"$set": {"status": "rejected"}})
            bot.edit_message_text("❌ تم الرفض.", chat_id=call.message.chat.id, message_id=call.message.message_id)

def process_transfer_to_games(message):
    try:
        amount = float(message.text)
        user = get_user(message.from_user.id)
        if amount <= 0 or user['balance'] < amount:
            bot.reply_to(message, "❌ الرصيد الأساسي غير كافٍ أو المبلغ خاطئ.")
            return
        users_col.update_one({"user_id": user['user_id']}, {"$inc": {"balance": -amount, "game_balance": amount}})
        add_transaction(user['user_id'], "تحويل للألعاب", amount)
        bot.reply_to(message, f"✅ تم تحويل {amount} ل.س إلى رصيد الألعاب.", reply_markup=main_menu())
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال رقم صحيح.")

def process_transfer_to_main(message):
    try:
        amount = float(message.text)
        user = get_user(message.from_user.id)
        if amount <= 0 or user['game_balance'] < amount:
            bot.reply_to(message, "❌ رصيد الألعاب غير كافٍ أو المبلغ خاطئ.")
            return
        users_col.update_one({"user_id": user['user_id']}, {"$inc": {"game_balance": -amount, "balance": amount}})
        add_transaction(user['user_id'], "سحب من الألعاب", amount)
        bot.reply_to(message, f"✅ تم سحب {amount} ل.س إلى الرصيد الأساسي.", reply_markup=main_menu())
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال رقم صحيح.")

def process_deposit_amount(message, method):
    try:
        amount = float(message.text)
        if method == "sham" and amount < 50:
            bot.reply_to(message, "❌ الحد الأدنى للإيداع عبر شام كاش هو 50 ليرة سورية جديدة.")
            return
        elif method in ["usdt_trc", "usdt_bep", "cwallet"] and amount < 2:
            bot.reply_to(message, "❌ الحد الأدنى للإيداع هو 2$.")
            return
        msg = bot.send_message(message.chat.id, "أرسل رقم العملية (Transaction ID) لتأكيد التحويل:")
        bot.register_next_step_handler(msg, process_deposit_tx, method, amount)
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال رقم صحيح.")

def process_deposit_tx(message, method, amount):
    tx_id = message.text
    user_id = message.from_user.id
    req_col.insert_one({"user_id": user_id, "type": "شحن", "method": method, "amount": amount, "details": tx_id, "status": "pending", "date": datetime.now().strftime("%Y-%m-%d %H:%M")})
    bot.reply_to(message, "⏳ تم استلام طلب الشحن، سيتم مراجعته من قبل الإدارة قريباً.", reply_markup=main_menu())
    try: bot.send_message(ADMIN_ID, f"🔔 طلب شحن جديد!\n👤 المستخدم: {user_id}\n💵 المبلغ: {amount}\n📄 رقم العملية: {tx_id}")
    except: pass

def process_withdraw_address(message, method):
    address = message.text
    msg = bot.send_message(message.chat.id, "أرسل المبلغ الذي تريد سحبه (أرقام فقط):")
    bot.register_next_step_handler(msg, process_withdraw_amount, method, address)

def process_withdraw_amount(message, method, address):
    try:
        amount = float(message.text)
        if method == "sham" and amount < 500:
            bot.reply_to(message, "❌ الحد الأدنى للسحب عبر شام كاش هو 500 ليرة سورية جديدة.")
            return
        elif method in ["usdt_trc", "usdt_bep", "cwallet"] and amount < 10:
            bot.reply_to(message, "❌ الحد الأدنى للسحب هو 10$.")
            return
        user = get_user(message.from_user.id)
        if amount <= 0 or user['balance'] < amount:
            bot.reply_to(message, "❌ الرصيد غير كافٍ أو المبلغ خاطئ.")
            return
        users_col.update_one({"user_id": user['user_id']}, {"$inc": {"balance": -amount}})
        req_col.insert_one({"user_id": user['user_id'], "type": "سحب", "method": method, "amount": amount, "details": address, "status": "pending", "date": datetime.now().strftime("%Y-%m-%d %H:%M")})
        bot.reply_to(message, "⏳ تم استلام طلب السحب، سيتم تحويل المبلغ خلال 24 ساعة.", reply_markup=main_menu())
        try: bot.send_message(ADMIN_ID, f"🔔 طلب سحب جديد!\n👤 المستخدم: {user['user_id']}\n💵 المبلغ: {amount}\n💳 العنوان: {address}")
        except: pass
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال رقم صحيح.")

def process_gift_code(message):
    code = message.text.strip().upper()
    res = codes_col.find_one({"code": code})
    if not res:
        bot.reply_to(message, "❌ الكود غير صحيح أو منتهي.")
        return
    if res['uses'] >= res['max_uses']:
        bot.reply_to(message, "❌ هذا الكود وصل للحد الأقصى للاستخدام.")
        return
    user = get_user(message.from_user.id)
    users_col.update_one({"user_id": user['user_id']}, {"$inc": {"game_balance": res['amount']}})
    codes_col.update_one({"code": code}, {"$inc": {"uses": 1}})
    add_transaction(user['user_id'], "كود هدية", res['amount'])
    bot.reply_to(message, f"🎉 مبروك! تم إضافة {res['amount']} ل.س لرصيد الألعاب.", reply_markup=main_menu())

def process_gift_user(message):
    try:
        target_id = int(message.text)
        if target_id == message.from_user.id:
            bot.reply_to(message, "❌ لا يمكنك إهداء نفسك!")
            return
        if not get_user(target_id):
            bot.reply_to(message, "❌ هذا المستخدم غير مسجل في البوت.")
            return
        msg = bot.send_message(message.chat.id, "أدخل المبلغ الذي تريد إهداؤه:")
        bot.register_next_step_handler(msg, process_gift_amount, target_id)
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال آي دي صحيح.")

def process_gift_amount(message, target_id):
    try:
        amount = float(message.text)
        user = get_user(message.from_user.id)
        if amount <= 0 or user['balance'] < amount:
            bot.reply_to(message, "❌ الرصيد الأساسي غير كافٍ.")
            return
        users_col.update_one({"user_id": user['user_id']}, {"$inc": {"balance": -amount}})
        users_col.update_one({"user_id": target_id}, {"$inc": {"balance": amount}})
        add_transaction(user['user_id'], "إهداء رصيد", -amount)
        add_transaction(target_id, "استلام هدية", amount)
        bot.reply_to(message, f"✅ تم إهداء {amount} ل.س بنجاح.", reply_markup=main_menu())
        try: bot.send_message(target_id, f"🎁 تلقيت هدية بقيمة {amount} ل.س من مستخدم آخر!")
        except: pass
    except ValueError: bot.reply_to(message, "❌ الرجاء إدخال رقم صحيح.")

def process_admin_gen_code(message):
    try:
        parts = message.text.split()
        amount, max_uses = float(parts[0]), int(parts[1])
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        codes_col.insert_one({"code": code, "amount": amount, "max_uses": max_uses, "uses": 0})
        bot.reply_to(message, f"✅ تم إنشاء الكود بنجاح:\n{code}\nالقيمة: {amount}\nالاستخدامات: {max_uses}")
    except: bot.reply_to(message, "❌ خطأ في الصيغة. جرب: 100 10")

def process_admin_broadcast(message):
    users = list(users_col.find({}, {"user_id": 1}))
    count = 0
    for u in users:
        try:
            bot.send_message(u['user_id'], message.text)
            count += 1
        except: pass
    bot.reply_to(message, f"✅ تم إرسال الرسالة إلى {count} مستخدم.")

def process_admin_edit_offers(message):
    settings_col.update_one({"key": "offers"}, {"$set": {"value": message.text}})
    bot.reply_to(message, "✅ تم تحديث العروض بنجاح.")

app = Flask(__name__)

@app.route('/')
def health_check():
    return "Bot is running!", 200

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

@app.route('/api/balance', methods=['POST'])
def update_balance():
    data = request.json
    if not data:
        return jsonify({"status": "error", "message": "No data provided"}), 400
    user_id = data.get('userId')
    action = data.get('action')
    amount = data.get('amount')
    if not user_id or not action or amount is None:
        return jsonify({"status": "error", "message": "Missing parameters"}), 400
    try:
        user_id = int(user_id)
        amount = float(amount)
    except ValueError:
        return jsonify({"status": "error", "message": "Invalid parameter types"}), 400
    if action == 'deduct':
        users_col.update_one({"user_id": user_id}, {"$inc": {"game_balance": -amount}})
        add_transaction(user_id, "لعب في السلوت", -amount)
    elif action == 'add':
        users_col.update_one({"user_id": user_id}, {"$inc": {"game_balance": amount}})
        add_transaction(user_id, "أرباح السلوت", amount)
            user = get_user(user_id)
    return jsonify({"status": "success", "new_balance": user.get('game_balance', 0) if user else 0})

@app.route('/api/get_balance', methods=['GET'])
def get_balance():
    user_id = request.args.get('userId')
    if not user_id:
        return jsonify({"status": "error", "message": "Missing userId"}), 400
    user = get_user(int(user_id))
    if not user:
        return jsonify({"status": "error", "message": "User not found"}), 404
    return jsonify({"status": "success", "balance": user.get('game_balance', 0)})

def run_bot():
    print("Bot is polling...")
    bot.infinity_polling(timeout=20, long_polling_timeout=15)

if __name__ == "__main__":
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.daemon = True
    bot_thread.start()
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)
    
