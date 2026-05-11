from aiogram.fsm.state import State, StatesGroup


class ProfileForm(StatesGroup):
    channel_name = State()
    channel_link = State()
    description = State()
    subscribers = State()
    tags = State()
    content_type = State()
    status = State()
    art_examples = State()
