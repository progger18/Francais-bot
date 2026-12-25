import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# Обязательные к импорту файлы
from app.config import settings
from app.database import SessionLocal, engine
from app.models import Lexeme, ReviewCard, User, UserVocabulary
from app.services import add_word, get_or_create_telegram_user
from app.worker.broker import generate_word_audio

logging.basicConfig(level=logging.INFO)
router = Router()

@router.message(CommandStart())
async def start(message: Message) -> None:
    if message.from_user is None:
        return
    async with SessionLocal() as session:
        async with session.begin():
            await get_or_create_telegram_user(
                session,
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name,
            )
    text = (
        f"Bonjour, {message.from_user.first_name}!\n\n"
        "Я помогу вести французский словарь и повторять слова.\n\n"
        "Команды:\n"
        "/add bonjour | здравствуйте - добавить слово\n"
        "/words - показать последние слова"
        "/review - сколько карточек ожидает повторения"
    )
    markup = None
    if settings.public_base_url.startswith("https://"):
        markup = InlineKeyboardMarkup(
            inline_keyboard = [
                [InlineKeyboardButton(text="Открыть платформу", web_app=WebAppInfo(url=settings.public_base_url))],
            ]
        )
    await message.answer(text, reply_markup=markup)

@router.message(Command("add"))
async def add_word_command(message: Message) -> None:
    if message.from_user is None or not message.text:
        return
    payload = message.text.partition(" ")[2]
    if "|" not in payload:
        await message.answer("Формат: /add bonjour | здравствуйте")
        return
    lemma, translation = (part.strip() for part in payload.split("|", 1))
    if not lemma or not translation:
        await message.answer("Укажи французское слово, и перевод.")
        return
    async with SessionLocal() as session:
        async with session.begin():
            user = await get_or_create_telegram_user(
                session,
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name,
            )
            lexeme, _, created = await add_word(
                session, user.id, lemma, translation, source="telegram"
            )
    if created:
        try:
            await generate_word_audio.kiq(str(lexeme.id))
            await message.answer(f"Добавлено: {lemma} -- {translation}. Озвучка поставлена в очередь")
        except Exception:
            await message.answer(f"Добавлено: {lemma} -- {translation}. Озвучку пока не удалось поставить в очередь")
    else:
        await message.answer(f"Слово {lemma} уже есть в твоём словаре.")

@router.message(Command("words"))
async def show_words(message: Message) -> None:
    if message.from_user is None:
        return
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == message.from_user.id))
        if user is None:
            await message.answer("Сначала отправь /start.")
            return
        rows = (await session.execute(
            select(Lexeme.lemma, Lexeme.translation_ru)
            .join(UserVocabulary, UserVocabulary.lexeme_id == Lexeme.id)
            .where(UserVocabulary.user_id == user.id)
            .order_by(UserVocabulary.added_at.desc())
            .limit(15)
        )).all()
        if not rows:
            await message.answer("Словарь пока пуст. Добавь слово командой /add bonjour | привет")
        else:
            await message.answer("\n".join(f"{lemma} -- {translation}" for lemma, translation in rows))

# Дописать команду обзора
@router.message(Command("review"))

async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is empty. Set it in .env before starting the bot profile")

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher(bot)
    dispatcher.include_router(router)

    try:
        await dispatcher.start_polling()
    finally:
        await bot.session.close()
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())