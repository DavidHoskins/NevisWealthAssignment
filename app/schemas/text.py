import unicodedata


def is_control(char: str) -> bool:
    return unicodedata.category(char) == "Cc"


def is_invisible(char: str) -> bool:
    return char.isspace() or unicodedata.category(char) == "Cf"


def nfc_text(value: object) -> object:
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize("NFC", value)
    return "" if all(map(is_invisible, value)) else value
