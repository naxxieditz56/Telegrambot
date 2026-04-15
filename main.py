import os
import time
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("Missing BOT_TOKEN or HF_TOKEN in environment variables.")

# 2. Initialize Telegram Bot and Flask App
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# 3. Initialize OpenAI Client (using Hugging Face Router)
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# 4. Handle incoming Telegram messages
@bot.message_handler(func=lambda message: True)
def handle_chat(message):
    try:
        # Show "typing..." status in Telegram
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Request completion from DeepSeek via the HF router
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1:novita",
            messages=[
                {"role": "user", "content": message.text}
            ]
        )
        
        # Extract the bot's response
        reply_text = chat_completion.choices[0].message.content
        
        # Send the response back to the user
        bot.reply_to(message, reply_text)
        
    except Exception as e:
        print(f"Error generating response: {e}")
        bot.reply_to(message, "Sorry, I encountered an error while thinking. Please try again.")

# 5. Flask Webhook Route for Telegram
@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook():
    # Receive updates from Telegram and feed them to the bot
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

# 6. Health Check Route for Render
@app.route('/')
def index():
    return "Bot is running beautifully!", 200

# 7. Start the Web Server and Register Webhook
if __name__ == "__main__":
    # Remove any existing webhooks
    bot.remove_webhook()
    time.sleep(1)
    
    # Render automatically provides RENDER_EXTERNAL_URL for web services
    render_url = os.environ.get("RENDER_EXTERNAL_URL")
    
    if render_url:
        # Set the webhook to the Render URL
        bot.set_webhook(url=f"{render_url}/{BOT_TOKEN}")
        print(f"Webhook set to: {render_url}/{BOT_TOKEN}")
    else:
        print("RENDER_EXTERNAL_URL not found. Webhook not set.")

    # Get Render's assigned port (defaults to 10000 locally)
    port = int(os.environ.get("PORT", 10000))
    
    # Run the Flask app
    app.run(host="0.0.0.0", port=port)
