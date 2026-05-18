from aiogram.fsm.state import State, StatesGroup


class DonationForm(StatesGroup):
    custom_amount = State()
