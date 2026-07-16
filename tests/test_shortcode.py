import pytest

from app.shortcode import ALPHABET, MAX_ATTEMPTS, generate_code, generate_unique_code, is_valid_code


def test_generate_code_respeta_longitud_y_alfabeto() -> None:
    code = generate_code(7)
    assert len(code) == 7
    assert all(char in ALPHABET for char in code)


def test_generate_code_no_repite_en_lote() -> None:
    codes = {generate_code(7) for _ in range(200)}
    assert len(codes) == 200


@pytest.mark.parametrize(
    ("code", "esperado"),
    [
        ("abc1234", True),
        ("ABCdef9", True),
        ("a" * 32, True),
        ("abc", False),
        ("a" * 33, False),
        ("abc-123", False),
        ("abc 123", False),
        ("", False),
    ],
)
def test_is_valid_code(code: str, esperado: bool) -> None:
    assert is_valid_code(code) is esperado


def test_generate_unique_code_reintenta_ante_colision() -> None:
    intentos: list[str] = []

    def exists(code: str) -> bool:
        intentos.append(code)
        return len(intentos) < 3

    code = generate_unique_code(7, exists)
    assert len(intentos) == 3
    assert code == intentos[-1]


def test_generate_unique_code_falla_tras_agotar_intentos() -> None:
    intentos: list[str] = []

    def siempre_existe(code: str) -> bool:
        intentos.append(code)
        return True

    with pytest.raises(RuntimeError):
        generate_unique_code(7, siempre_existe)
    assert len(intentos) == MAX_ATTEMPTS
