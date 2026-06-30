from enum import Enum


class AvatarColors(Enum):
    """Коллекция цветов для аватарок."""

    GREEN = '#66BB6A'
    BROWN = '#8D6E63'
    PURPLE = '#AB47BC'
    ORANGE = '#FFA726'
    INDIGO = '#5C6BC0'
    SLATE_GRAY = '#78909C'


AVATAR_SIZE = (200, 200)
AVATAR_FONT_SIZE = 100
AVATAR_TEXT_COLOR = 'white'

# Ограничения по длине полей для модели User
USER_NAME_MAX_LENGTH = 124
USER_SURNAME_MAX_LENGTH = 124
USER_PHONE_MAX_LENGTH = 12
USER_ABOUT_MAX_LENGTH = 256

# Настройки и ограничения для модели Project
PROJECT_NAME_MAX_LENGTH = 200
PROJECT_STATUS_MAX_LENGTH = 6
PROJECT_STATUS_OPEN = 'open'
PROJECT_STATUS_CLOSED = 'closed'

SKILL_NAME_MAX_LENGTH = 124

PAGINATION_PER_PAGE = 12
