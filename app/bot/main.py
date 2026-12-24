import asyncio
import logging

from aiogram import Bot, Dispatcher, Router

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