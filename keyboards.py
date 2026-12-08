from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

BTN_ADD = "➕ Добавить карточку"
BTN_DELETE = "🗑 Удалить карточку"
BTN_ALL = "📚 Все карточки"
BTN_TRAIN = "🎲 20 случайных слов"
BTN_MENU = "🔙 Вернуться в меню"


def get_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_TRAIN)],
            [KeyboardButton(text=BTN_ADD), KeyboardButton(text=BTN_DELETE)],
            [KeyboardButton(text=BTN_ALL)]
        ],
        resize_keyboard=True
    )


def get_back_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_MENU)]],
        resize_keyboard=True
    )
