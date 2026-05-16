import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
import google.generativeai as genai
from PIL import Image
from dotenv import load_dotenv

# .env fayldan o'zgaruvchilarni yuklash
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Loglarni sozlash (Xatoliklarni ko'rish uchun)
logging.basicConfig(level=logging.INFO)

# Telegram Bot va Dispatcher-ni ishga tushirish
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Google Gemini-ni sozlash
genai.configure(api_key=GEMINI_API_KEY)
# Matn va rasmlar bilan yaxshi ishlaydigan model
model = genai.GenerativeModel('gemini-2.5-flash') 

@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    await message.answer(
        "Salom! Men aqlli AI botman.\n\n"
        "✍️ Menga xohlagan savolingizni bering (matn ko'rinishida).\n"
        "🖼 Yoki biror veb-sayt rasmini yuboring, men uni HTML/CSS kodiga o'g'rib beraman!"
    )

# 1. Matnli xabarlarni qayta ishlash (Chat GPT/Gemini funksiyasi)
@dp.message(F.text)
async def handle_text_message(message: types.Message):
    # Bot "yozmoqda..." holatiga o'tadi
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    try:
        # Foydalanuvchi matnini Gemini-ga yuboramiz
        response = model.generate_content(message.text)
        await message.answer(response.text)
    except Exception as e:
        logging.error(f"Xatolik yuz berdi: {e}")
        await message.answer("Kechirasiz, so'rovingizni qayta ishlashda xatolik yuz berdi.")

# 2. Rasmlarni qayta ishlash (Image-to-Code funksiyasi)
@dp.message(F.photo)
async def handle_image_message(message: types.Message):
    # Bot "fayl yuklamoqda..." holatiga o'tadi
    await bot.send_chat_action(chat_id=message.chat.id, action="upload_document")
    await message.answer("Rasmni qabul qildim. Uni tahlil qilib, kod yozyapman, iltimos kuting...")

    try:
        # Eng yuqori sifatli rasmni tanlab olamiz
        photo = message.photo[-1]
        file_info = await bot.get_file(photo.file_id)
        
        # Rasmni vaqtincha serverga yuklab olamiz
        image_path = f"downloads/{photo.file_id}.jpg"
        os.makedirs("downloads", exist_ok=True)
        await bot.download_file(file_info.file_path, image_path)

        # Rasmni ochamiz
        img = Image.open(image_path)

        # Sun'iy intellektga aniq vazifa (Prompt) beramiz
        prompt = (
            "Siz professional Frontend dasturchisiz. "
            "Ushbu yuborilgan rasmdagi veb-sayt dizaynini diqqat bilan tahlil qiling va "
            "uni xuddi o'zidek qiladigan to'liq HTML va CSS kodini yozib bering. "
            "Kod toza, zamonaviy va moslashuvchan (responsive) bo'lsin."
        )

        # Rasm va promptni modelga yuboramiz
        response = model.generate_content([prompt, img])
        result_text = response.text

        # Agar kod uzun bo'lsa, xabar sig'masligi mumkin (Telegramda limit 4096 belgi)
        # Shuning uchun kodni .txt fayl qilib yuboramiz
        if len(result_text) > 3500:
            file_name = f"downloads/index_{message.from_user.id}.html"
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(result_text)
            
            # Faylni foydalanuvchiga yuborish
            document = types.FSInputFile(file_name)
            await message.answer_document(document, caption="Siz so'ragan veb-sayt kodi tayyor!")
            os.remove(file_name) # Vaqtinchalik faylni o'chirish
        else:
            await message.answer(f"```html\n{result_text}\n```", parse_mode="MarkdownV2")

        # Yuklab olingan rasmni o'chirib tashlaymiz
        os.remove(image_path)

    except Exception as e:
        logging.error(f"Rasmni qayta ishlashda xatolik: {e}")
        await message.answer("Rasmdan kod yaratishda xatolik yuz berdi. Rasm sifati yaxshi ekanligiga ishonch hosil qiling.")

# Botni doimiy ishga tushirish (Polling)
if __name__ == '__main__':
    import asyncio
    asyncio.run(dp.start_polling(bot))