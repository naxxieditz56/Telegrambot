import os
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("Please set both BOT_TOKEN and HF_TOKEN environment variables.")

# 2. Initialize Telegram Bot & Flask App
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# 3. Initialize OpenAI Client (using Hugging Face Router)
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN
)

# 4. Telegram Bot Handlers
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Hello! I am an AI assistant powered by DeepSeek-R1. How can I help you today?")

@bot.message_handler(func=lambda message: True)
def echo_message(message):
    bot.send_chat_action(message.chat.id, "typing")
    try:
        messages = [{"role": "user", "content": message.text}]
        response = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1:novita",
            messages=messages
        )
        bot.reply_to(message, response.choices[0].message.content)
    except Exception as e:
        bot.reply_to(message, f"An error occurred: {str(e)}")

# 5. Flask Route (Webhook handling)
@app.route('/', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return '!', 200
    else:
        return 'Invalid content type', 400

# 6. Flask Route (Confirmation - For Testing)
@app.route('/', methods=['GET'])
def confirm():
    return "Bot is running!", 200

# 7. Configure Webhook (Render environment only)
if 'RENDER_EXTERNAL_URL' in os.environ:
    external_url = os.environ.get('RENDER_EXTERNAL_URL')
    bot.remove_webhook()
    bot.set_webhook(url=external_url + '/')

if __name__ == '__main__':
    # Running via Render
    if 'RENDER_EXTERNAL_URL' in os.environ:
        app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
    # Running Locally
    else:
        # Start Flask app in a separate thread
        from threading import Thread
        thread = Thread(target=app.run, kwargs={'debug': True, 'use_reloader': False})
        thread.start()
        # Start polling
        bot.infinity_polling()
