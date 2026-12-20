
import asyncpg

from config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)


db = None


async def connect_db():
    global db

    try:
        db = await asyncpg.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )

        print("Database connected!")

    except Exception as e:
        print(f"Database connection error: {e}")
        raise


async def create_tables():
    await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT UNIQUE NOT NULL,
            language VARCHAR(5) DEFAULT 'en',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    await db.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT NOT NULL,
            report_text TEXT NOT NULL,
            status VARCHAR(20) DEFAULT 'PENDING'
            CHECK (status IN (
                'PENDING',
                'UNDER_REVIEW',
                'SUSPICIOUS',
                'UNVERIFIED',
                'RESOLVED'
            )),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    await db.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT NOT NULL,
            advertisement TEXT NOT NULL,
            detected_phrases TEXT,
            ai_result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    print("Database tables created!")


async def save_user(telegram_id, language):
    await db.execute("""
        INSERT INTO users (telegram_id, language)
        VALUES ($1, $2)
        ON CONFLICT (telegram_id)
        DO UPDATE SET language = $2
    """, telegram_id, language)

    print("User saved!")


async def get_user_language(telegram_id):
    result = await db.fetchrow(
        "SELECT language FROM users WHERE telegram_id = $1",
        telegram_id
    )

    if result:
        return result["language"]

    return None


async def save_report(telegram_id, report_text):
    await db.execute("""
        INSERT INTO reports (telegram_id, report_text)
        VALUES ($1, $2)
    """, telegram_id, report_text)

    print("Report saved!")


async def close_db():
    global db

    if db and not db.is_closed():
        await db.close()
        print("Database connection closed.")


async def save_analysis(telegram_id, advertisement, warnings, ai_result):
    await db.execute("""
        INSERT INTO analyses (
            telegram_id,
            advertisement,
            detected_phrases,
            ai_result
        )
        VALUES ($1, $2, $3, $4)
    """,
    telegram_id,
    advertisement,
    ", ".join(warnings),
    ai_result
    )

    print("Analysis saved!")


async def get_pending_reports():
    reports = await db.fetch("""
        SELECT id, telegram_id, report_text, status, created_at
        FROM reports
        WHERE status = 'PENDING'
        ORDER BY created_at DESC
    """)

    return reports


async def update_report_status(report_id, status):
    result = await db.execute("""
        UPDATE reports
        SET status = $1
        WHERE id = $2
    """, status, report_id)

    return result == "UPDATE 1"


async def get_all_reports(page):
    limit = 5
    offset = (page - 1) * limit

    reports = await db.fetch("""
        SELECT id, telegram_id, report_text, status, created_at
        FROM reports
        ORDER BY created_at DESC
        LIMIT $1 OFFSET $2
    """, limit, offset)

    return reports


async def get_report_stats():
    result = await db.fetchrow("""
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE status = 'PENDING') AS pending,
            COUNT(*) FILTER (WHERE status = 'UNDER_REVIEW') AS under_review,
            COUNT(*) FILTER (WHERE status = 'SUSPICIOUS') AS suspicious,
            COUNT(*) FILTER (WHERE status = 'UNVERIFIED') AS unverified,
            COUNT(*) FILTER (WHERE status = 'RESOLVED') AS resolved
        FROM reports
    """)

    return result


async def get_report_by_id(report_id):
    report = await db.fetchrow(
        "SELECT telegram_id FROM reports WHERE id = $1",
        report_id
    )
    return report
