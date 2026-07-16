import secrets
import string
from collections.abc import Callable

ALPHABET = string.ascii_letters + string.digits
MIN_LENGTH = 4
MAX_LENGTH = 32
MAX_ATTEMPTS = 5


def generate_code(length: int) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def is_valid_code(code: str) -> bool:
    return MIN_LENGTH <= len(code) <= MAX_LENGTH and all(char in ALPHABET for char in code)


def generate_unique_code(length: int, exists: Callable[[str], bool]) -> str:
    for _ in range(MAX_ATTEMPTS):
        code = generate_code(length)
        if not exists(code):
            return code
    raise RuntimeError("no se pudo generar un código único tras varios intentos")
