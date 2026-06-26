import sys
import re
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
import config


logging.basicConfig(level=logging.INFO)


DEBUG_MODE = False
TOKEN = config.BOT_TOKEN

if len(sys.argv) > 1:
    for arg in sys.argv:
        if arg.startswith("--token="):
            TOKEN = arg.split("=")[1]
        elif arg == "--debug":
            DEBUG_MODE = True
            logging.getLogger().setLevel(logging.DEBUG)

if DEBUG_MODE:
    print("⚠ Бот запущен в режиме DEBUG")


bot = Bot(token=TOKEN, default_properties=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
dp = Dispatcher()



def get_portfolio_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="👋 О себе", callback_data="btn_about")
    builder.button(text="🎯 Моя цель", callback_data="btn_goal")
    builder.button(text="🚀 Как пришел в IT", callback_data="btn_history")
    builder.button(text="🧠 Мой ментор", callback_data="btn_mentor")
    builder.button(text="📈 Точка А → Б", callback_data="btn_progress")
    builder.button(text="🎨 Хобби", callback_data="btn_hobbies")
    builder.button(text="💻 Лучшие работы", callback_data="btn_projects")
    builder.button(text="🔗 GitHub", callback_data="btn_github")
    builder.adjust(2)
    return builder.as_markup()



@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    welcome_text = (
        f"Привет, {message.from_user.first_name}! 🚀\n\n"
        "Добро пожаловать в мой бот-портфолио. Здесь ты можешь узнать все о моих навыках, "
        "проектах и целях. Используй кнопки ниже или команды меню.\n\n"
        "💬 **А еще ты можешь просто написать мне любой вопрос!** На свободные вопросы ответит мой ИИ-ассистент."
    )
    await message.answer(welcome_text, reply_markup=get_portfolio_keyboard())



@dp.message(Command(commands=list(config.PORTFOLIO_DATA.keys())))
async def send_command_block(message: types.Message, command: Command):

    command_name = command.command
    text = config.PORTFOLIO_DATA.get(command_name, "Раздел не найден.")
    await message.answer(text, reply_markup=get_portfolio_keyboard())



@dp.callback_query(lambda c: c.data and c.data.startswith('btn_'))
async def process_callback(callback_query: types.CallbackQuery):
    block_key = callback_query.data.replace("btn_", "")
    text = config.PORTFOLIO_DATA.get(block_key, "Информация отсутствует.")

    try:
        await bot.answer_callback_query(callback_query.id)
        await bot.send_message(callback_query.from_user.id, text, reply_markup=get_portfolio_keyboard())
    except Exception as e:
        logging.error(f"Ошибка при обработке кнопки: {e}")


import httpx


async def ask_ai_model(user_question: str) -> str:

    if config.AI_API_KEY == "ТВОЙ_OPENAI_API_KEY" or not config.AI_API_KEY:
        return "🤖 Привет! API ключ не настроен, но я точно знаю, что автор этого бота — гениальный разработчик!"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={config.AI_API_KEY}"

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": f"{config.AI_SYSTEM_PROMPT}\n\nПользователь спрашивает: {user_question}"}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7
        }
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=15.0)


            if response.status_code == 200:
                result = response.json()
                logging.info(f"Ответ от Gemini API: {result}")

                if 'candidates' in result and result['candidates']:
                    candidate = result['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        return candidate['content']['parts'][0]['text']

                if 'promptFeedback' in result:
                    return "🤖 Извини, на такие темы я не общаюсь. Давай лучше про геймдев"

                return "🤖 Что-то пошло не так при генерации. Попробуй еще раз!"


            else:
                logging.error(f"Gemini API Error {response.status_code}: {response.text}")
                return (
                    "🤖 *Арсен (ИИ):* Сорри у меня сервер перегружен "

                )

    except Exception as e:
        logging.error(f"Ошибка при запросе или разборе ответа Gemini: {e}")
        return "🤖 На сервере ИИ произошел сбой. Попробуй использовать кнопки ниже!"


@dp.message()
async def handle_free_text(message: types.Message):

    user_text = message.text


    email_regex = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    if re.search(email_regex, user_text):
        await message.answer("📩 О, я заметил email в твоем сообщении! Обязательно передам его автору для связи.")
        return


    await bot.send_chat_action(chat_id=message.chat.id, action="typing")

    try:
        ai_response = await ask_ai_model(user_text)
        await message.answer(ai_response, reply_markup=get_portfolio_keyboard())
    except Exception as e:
        logging.error(f"Ошибка ИИ: {e}")
        await message.answer("Извини, мой ИИ-модуль сейчас перезагружается. Попробуй использовать кнопки!")



if __name__ == "__main__":
    print("🤖 Бот успешно запущен...")
    try:
        dp.run_polling(bot)
    except KeyboardInterrupt:
        print("Бот остановлен.")