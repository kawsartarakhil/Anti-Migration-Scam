from aiogram import Bot, Dispatcher
from openai import AsyncOpenAI

from config import BOT_TOKEN, AI_API_KEY, AI_BASE_URL

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

ai_client = AsyncOpenAI(
    api_key=AI_API_KEY,
    base_url=AI_BASE_URL
)