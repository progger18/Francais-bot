import random
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

import database as db
from states import CardStates
from keyboards import (
    get_main_menu, get_back_menu,
    BTN_ADD, BTN_DELETE, BTN_ALL, BTN_TRAIN, BTN_MENU
)

router = Router()


# --- Навигация и старт ---

@router.message(CommandStart())
@router.message(F.text == BTN_MENU)
async def cmd_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Главное меню. Выберите действие:",
        reply_markup=get_main_menu()
    )


# --- Добавление карточки ---

@router.message(F.text == BTN_ADD)
async def start_add_card(message: Message, state: FSMContext):
    await state.set_state(CardStates.waiting_for_fr)
    await message.answer(
        "Введите слово или фразу на **французском языке**:",
        parse_mode="Markdown",
        reply_markup=get_back_menu()
    )


@router.message(CardStates.waiting_for_fr)
async def process_fr_word(message: Message, state: FSMContext):
    await state.update_data(fr_word=message.text)
    await state.set_state(CardStates.waiting_for_ru)
    await message.answer("Теперь введите **перевод на русский**:", parse_mode="Markdown")


@router.message(CardStates.waiting_for_ru)
async def process_ru_word(message: Message, state: FSMContext):
    data = await state.get_data()
    fr_word = data["fr_word"]
    ru_word = message.text

    db.add_card(message.from_user.id, fr_word, ru_word)
    await state.clear()
    await message.answer(
        f"✅ Карточка добавлена:\n🇫🇷 {fr_word} — 🇷🇺 {ru_word}",
        reply_markup=get_main_menu()
    )


# --- Просмотр всех карточек ---

@router.message(F.text == BTN_ALL)
async def show_all_cards(message: Message):
    cards = db.get_all_cards(message.from_user.id)
    if not cards:
        await message.answer("У вас пока нет ни одной карточки.")
        return

    lines = [f"<b>{card_id}.</b> {fr} — {ru}" for card_id, fr, ru in cards]
    text = "📚 <b>Ваши карточки:</b>\n\n" + "\n".join(lines)

    # Разбивка сообщения, если слов слишком много (лимит Telegram 4096 символов)
    for i in range(0, len(text), 4000):
        await message.answer(text[i:i + 4000], parse_mode="HTML")


# --- Удаление карточки ---

@router.message(F.text == BTN_DELETE)
async def start_delete_card(message: Message, state: FSMContext):
    cards = db.get_all_cards(message.from_user.id)
    if not cards:
        await message.answer("Список карточек пуст, удалять нечего.")
        return

    await state.set_state(CardStates.waiting_for_delete)
    await message.answer(
        "Введите **номер (ID)** карточки для удаления (номер можно посмотреть в разделе «Все карточки»):",
        parse_mode="Markdown",
        reply_markup=get_back_menu()
    )


@router.message(CardStates.waiting_for_delete)
async def process_delete_card(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введите число (ID карточки) или нажмите «Вернуться в меню».")
        return

    card_id = int(message.text)
    if db.delete_card(message.from_user.id, card_id):
        await state.clear()
        await message.answer(f"🗑 Карточка №{card_id} удалена.", reply_markup=get_main_menu())
    else:
        await message.answer("Карточка с таким номером не найдена. Попробуйте еще раз.")


# --- Тренировка: 20 случайных слов ---

async def send_next_question(message: Message, state: FSMContext):
    data = await state.get_data()
    queue = data.get("queue", [])

    if not queue:
        score = data.get("score", 0)
        total = data.get("total", 0)
        await state.clear()
        await message.answer(
            f"🎉 Тренировка завершена!\nПравильных ответов: <b>{score} из {total}</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        return

    # Берем следующую карточку и случайно выбираем язык показа
    _, fr_word, ru_word = queue.pop(0)
    show_french = random.choice([True, False])

    if show_french:
        question_text = f"🇫🇷 Переведите на русский:\n\n<b>{fr_word}</b>"
        expected_answer = ru_word
    else:
        question_text = f"🇷🇺 Переведите на французский:\n\n<b>{ru_word}</b>"
        expected_answer = fr_word

    await state.update_data(queue=queue, expected=expected_answer)
    await message.answer(question_text, parse_mode="HTML", reply_markup=get_back_menu())


@router.message(F.text == BTN_TRAIN)
async def start_training(message: Message, state: FSMContext):
    cards = db.get_random_cards(message.from_user.id, limit=20)
    if not cards:
        await message.answer("Сначала добавьте хотя бы одну карточку!")
        return

    await state.set_state(CardStates.training)
    await state.update_data(queue=cards, score=0, total=len(cards))
    await message.answer(f"Начинаем! Слов в раунде: {len(cards)}")
    await send_next_question(message, state)


@router.message(CardStates.training)
async def check_training_answer(message: Message, state: FSMContext):
    data = await state.get_data()
    expected = data.get("expected", "")
    score = data.get("score", 0)

    user_ans = message.text.strip().lower()
    correct_ans = expected.strip().lower()

    if user_ans == correct_ans:
        score += 1
        await state.update_data(score=score)
        await message.answer("✅ Верно!")
    else:
        await message.answer(f"❌ Неверно.\nПравильный ответ: <b>{expected}</b>", parse_mode="HTML")

    await send_next_question(message, state)
