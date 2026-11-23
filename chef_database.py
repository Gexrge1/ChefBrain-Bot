import asyncio, aiosqlite, json

DB_PATH = "chef.db"


async def get_db():
    return await aiosqlite.connect(DB_PATH)


async def dbcreate_tables():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                language TEXT DEFAULT 'en'
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER PRIMARY KEY,
                recipes TEXT,

                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS allergies (
                user_id INTEGER PRIMARY KEY,
                dairy BOOLEAN NOT NULL DEFAULT FALSE,
                eggs BOOLEAN NOT NULL DEFAULT FALSE,
                peanuts BOOLEAN NOT NULL DEFAULT FALSE,
                treenuts BOOLEAN NOT NULL DEFAULT FALSE,
                wheat BOOLEAN NOT NULL DEFAULT FALSE,
                soy BOOLEAN NOT NULL DEFAULT FALSE,
                fish BOOLEAN NOT NULL DEFAULT FALSE,
                shellfish BOOLEAN NOT NULL DEFAULT FALSE,
                sesame BOOLEAN NOT NULL DEFAULT FALSE,

                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        await db.commit()



async def dbadd_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("""
            INSERT OR IGNORE INTO users (user_id)
            VALUES (?)
        """, (user_id,))
        await db.execute("""
            INSERT OR IGNORE INTO favorites (user_id)
            VALUES (?)
        """, (user_id,))
        await db.execute("""
            INSERT OR IGNORE INTO allergies (user_id)
            VALUES (?)
        """, (user_id,))

        await db.commit()



async def dbupdate_user_language(user_id: int, language: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (language, user_id)
        )

        await db.commit()


async def dbget_user_language(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT language FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            result = await cursor.fetchone()

        return result[0] if result else "en"


async def dbget_user_fav(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT recipes FROM favorites WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()

        if row is None or row[0] is None:
            return {"fav_dishes":{}}

        return json.loads(row[0])

async def db_update_user_fav(user_id: int, json_data: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE favorites SET recipes = ? WHERE user_id = ?",
            (json_data,user_id)
        )
        await db.commit()


async def dbget_user_allergie(user_id: int, allergy: str):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            f"SELECT {allergy} FROM allergies WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            result = await cursor.fetchone()

        return result[0] if result else "False"

async def db_toggle_allergy(user_id: int, allergy: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE allergies SET {allergy} = NOT {allergy} WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()

async def main():
    await dbcreate_tables()

if __name__ == "__main__":
    asyncio.run(main())

