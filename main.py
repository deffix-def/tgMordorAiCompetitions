import telebot
import json
from time import sleep
from threading import Timer
from datetime import datetime
from telebot import types

bot = telebot.TeleBot('')

def load_json(file):
    try:
        with open(file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        with open(file, 'w', encoding='utf-8') as f:
            json.dump({}, f, ensure_ascii=False, indent=4)
        return {}

members = load_json("members.json")

change_wait_list = {}
def send_pass_timer_change(user_id):
    if user_id in change_wait_list:
        type_change = change_wait_list[user_id]['type']
        change_wait_list.pop(user_id, None)
        try:
            if type_change == 'nick':
                bot.send_message(user_id, "Время для ввода ника истекло, прогресс сброшен. Введите /start для подачи новой работы.")
            elif type_change == 'description':
                bot.send_message(user_id, "Время для ввода описания истекло, прогресс сброшен. Введите /start для подачи новой работы.")
                del members[user_id]['works'][len(members[user_id]['works'])]
            else:
                bot.send_message(user_id, "Время для отправки работы истекло, прогресс сброшен. Введите /start для подачи новой работы.")
                del members[user_id]['works'][len(members[user_id]['works'])]
        except Exception as e:
            bot.send_message(1266975037, f'Ошибка при окончании времени у {user_id}:\n{e}')

def mention_none_error(user):
    if user == None:
        return 'None'
    else:
        return user.replace('_', '\_')
    
@bot.message_handler(content_types=['photo'])
def photo(message):
    user_id = str(message.from_user.id)
    if user_id in change_wait_list:
        change_entry = change_wait_list.pop(user_id)
        timer = change_entry['timer']
        if timer:
            timer.cancel()
        type_change = change_entry['type']
        if type_change == 'photo':
            photo = max(message.photo, key=lambda x: x.height)
            members[user_id]['works'][len(members[user_id]['works'])]['photo'] = photo.file_id
            with open("members.json", 'w', encoding='utf-8') as f:
                json.dump(members, f, ensure_ascii=False, indent=4)
            bot.send_photo(user_id, photo.file_id, caption=f"Ваша работа успешно принята! Введите /start, чтобы отправить ещё одну работу. Доступно работ для отправки {3 - len(members[user_id]['works'])}. Введённая Вами информация о работе:\n*Ник:* {members[user_id]['works'][len(members[user_id]['works'])]['nick']}\n*Описание:* {members[user_id]['works'][len(members[user_id]['works'])]['description']}", parse_mode='Markdown')
            text = f"🎨 Новая работа для розыгрыша «Искусство AI»\n\n👤 *Автор:* {members[user_id]['works'][len(members[user_id]['works'])]['nick']} | {'@' + members[user_id]['user'] if members[user_id]['user'] != 'None' else 'None'}\n📝 *Описание:* {members[user_id]['works'][len(members[user_id]['works'])]['description']}\n🆔 *ID участника:* {user_id}\n📅 *Время отправки:* {datetime.now()}\n🔢 *Кол-во работ у участника:* {len(members[user_id]['works'])}"
            bot.send_photo(-1003518073012, photo.file_id, caption=text, parse_mode='Markdown')

@bot.message_handler(content_types=['text'])
def main(message):
    user_id = str(message.from_user.id)
    text = message.text.strip().lower()
    type_chat = message.chat.type

    if type_chat == "private":
        if user_id in members:
            user_mention = mention_none_error(message.from_user.username)            
            if members[user_id]['user'] != user_mention:
                members[user_id]['user'] = user_mention
                with open("members.json", 'w', encoding='utf-8') as f:
                    json.dump(members, f, ensure_ascii=False, indent=4)
        if user_id in change_wait_list:
            if change_wait_list[user_id]['type'] != 'photo':
                change_entry = change_wait_list.pop(user_id)
                timer = change_entry['timer']
                if timer:
                    timer.cancel()
                type_change = change_entry['type']
                if type_change == 'nick':
                    nick = message.text.strip()
                    bot.send_message(user_id, f'Ваш ник успешно установлен: *{nick}*. Далее введите описание Вашей работы в течение 10-ти минут:\n*• Название работы\n• Какие инструменты AI использовались\n• О чём эта работа\n\nОтправьте описание одним сообщением!*', parse_mode='Markdown')
                    members[user_id]['works'][len(members[user_id]['works']) + 1] = {
                        'nick': nick
                    }
                    with open("members.json", 'w', encoding='utf-8') as f:
                        json.dump(members, f, ensure_ascii=False, indent=4)
                    timer = Timer(600, send_pass_timer_change, args=(user_id,))
                    timer.start()
                    type_change = 'description'
                    change_wait_list[user_id] = {
                        'timer': timer,
                        'type': type_change
                    }
                elif type_change == 'description':
                    description = message.text.strip()
                    bot.send_message(user_id, f'Вы успешно добавили описание для своей работы:\n*{description}*\n\nТеперь отправьте саму работу в виде изображения в течение двух минут.\n⚠️ *Отправляйте ТОЛЬКО изображение (JPG, PNG, GIF)*\n⚠️ *Максимальный размер: 10MB*', parse_mode='Markdown')
                    members[user_id]['works'][len(members[user_id]['works'])]['description'] = description
                    with open("members.json", 'w', encoding='utf-8') as f:
                        json.dump(members, f, ensure_ascii=False, indent=4)
                    timer = Timer(120, send_pass_timer_change, args=(user_id,))
                    timer.start()
                    type_change = 'photo'
                    change_wait_list[user_id] = {
                        'timer': timer,
                        'type': type_change
                    }
            else:
                bot.send_message(user_id, 'Бот принимает ТОЛЬКО изображения.')
            return

        if text == "/stats":
            bot.send_message(user_id, 'Приветствую! 👋🏼 \nДля начала продажи/покупки чего-либо напишите в чат "Начать сделку" и я отправлю вашу заявку на рассмотрение модерации. \nПримерное время рассмотрения: ~30 минут.')
        elif text == '/start':
            if user_id not in members:
                user_mention = mention_none_error(message.from_user.username)
                members[user_id] = {
                    'user': user_mention,
                    'works': {}
                }
                with open("members.json", 'w', encoding='utf-8') as f:
                    json.dump(members, f, ensure_ascii=False, indent=4)
            text = '🎨 Добро пожаловать в розыгрыш «Искусство AI»!\nДля того, чтобы продолжить участие в нашем розыгрыше, подпишитесь на всех спонсоров.'
            markup = types.InlineKeyboardMarkup(row_width=1)
            button = types.InlineKeyboardButton("Проверить подписки", callback_data='check')
            button1 = types.InlineKeyboardButton("Mordor HOT", url='https://t.me/mordor_hot')
            button2 = types.InlineKeyboardButton("Mordor Auction", url='https://t.me/mordorauction')
            button3 = types.InlineKeyboardButton("The Syndicate News", url='https://t.me/Syndicate01server')
            button4 = types.InlineKeyboardButton("Менеджер", url='https://t.me/MRPMEDIAMANAGER')
            markup.add(button1, button2, button3, button4, button)
            bot.send_message(user_id, text, reply_markup=markup)
        elif text == '/help':
            text = '*Основные команды:*\n• /start - Начать участие в розыгрыше.\n• /reset - Сбросить текущее состояние.\n• /stats - Общая статистика бота.\n• /help - Показать информацию об участии.\n\n*Процесс участия:*\n1. Подпишитесь на все каналы спонсоров\n2. Нажмите «Продолжить»\n3. Введите ваш никнейм\n4. Опишите работу\n5. Отправьте изображение\n6. Повторите для 2-3 работ (не более 3)\n'
            bot.send_message(user_id, text, parse_mode='Markdown')
        else:
            bot.send_message(user_id, "Извините, я не понимаю эту команду. Напишите /help для помощи.")


@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    user_id = str(call.from_user.id)
    cd = call.data
    if cd == 'check':
        channel_ids = [-1002326963304, -1002272372337, -1002294660076, -1003506219347]
        links = ['https://t.me/mordor_hot', 'https://t.me/mordorauction', 'https://t.me/Syndicate01server', 'https://t.me/MRPMEDIAMANAGER']
        channel_without_subs = ''
        for i, channel in enumerate(channel_ids):
            try: 
                chat_member = bot.get_chat_member(channel, user_id) 
                if chat_member.status != 'left': 
                    pass
                else:
                    channel_without_subs += '\n• ' + links[i]
            except Exception as e: 
                bot.send_message(1266975037, f'Ошибка при проверке подписок:\n{e}')
        if channel_without_subs != '':
            bot.answer_callback_query(callback_query_id=call.id, show_alert=True, text=f'❌ Вы ещё не подписаны на:{channel_without_subs}\n\nПодпишитесь и проверьте подписки снова.')
        else:
            keyboard = types.InlineKeyboardMarkup()
            button = types.InlineKeyboardButton("Продолжить", callback_data='next')
            keyboard.add(button)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Отлично! На одного человека принимается 3 работы, нажмите кнопку продолжить для участия.", reply_markup=keyboard)
    elif cd == 'next':
        if len(members[user_id]['works']) < 3:
            timer = Timer(120, send_pass_timer_change, args=(user_id,))
            timer.start()
            type_change = 'nick'
            change_wait_list[user_id] = {
                'timer': timer,
                'type': type_change
            }
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f'Введите Ваш ник для участия(будет отображаться в публикациях) в течение двух минут.'
            )
        else:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f'Вы уже отправили 3 работы, больше работ отправить не получится!'
            )

while True:
    try:
        bot.infinity_polling(timeout=40, long_polling_timeout = 5)
    except Exception as _ex:
        print(_ex)
        sleep(15)