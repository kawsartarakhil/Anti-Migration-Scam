
import asyncio

from connections import bot, dp
from handlers.start import router as start_router
from database import connect_db, close_db, create_tables


async def main():
    print("AMS Bot is starting...")

    await connect_db()
    await create_tables()

    dp.include_router(start_router)

    try:
        await dp.start_polling(bot)
    finally:
        await close_db()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
