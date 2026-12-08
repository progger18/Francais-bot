from aiogram.fsm.state import State, StatesGroup


class CardStates(StatesGroup):
    waiting_for_fr = State()       # Ожидание французского слова
    waiting_for_ru = State()       # Ожидание русского перевода
    waiting_for_delete = State()   # Ожидание ID карточки для удаления
    training = State()             # Режим повторения 20 случайных слов
