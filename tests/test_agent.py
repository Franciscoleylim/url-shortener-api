from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from agent import issue_agent
from agent.github_client import GitHubClient
from agent.issue_agent import (
    AI_NOTICE,
    Config,
    ConfigError,
    analyze_issue,
    format_comment,
    load_config,
    run,
)
from agent.prompts import SYSTEM_PROMPT, build_user_prompt

ENV_COMPLETO = {
    "GITHUB_TOKEN": "gh-token",
    "GITHUB_REPOSITORY": "usuario/repo",
    "ISSUE_NUMBER": "7",
    "OPENAI_API_KEY": "sk-clave",
}


def _config(dry_run: bool = True) -> Config:
    return Config(
        github_token="gh-token",
        repository="usuario/repo",
        issue_number=7,
        openai_api_key="sk-clave",
        model="gpt-5-mini",
        dry_run=dry_run,
    )


class FakeOpenAI:
    def __init__(self, text: str = "análisis del issue", refusal: str | None = None) -> None:
        self.requests: list[dict[str, Any]] = []
        message = SimpleNamespace(content=text, refusal=refusal)
        self._respuesta = SimpleNamespace(choices=[SimpleNamespace(message=message)])
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        self.requests.append(kwargs)
        return self._respuesta


def test_load_config_completa() -> None:
    config = load_config(ENV_COMPLETO)
    assert config.issue_number == 7
    assert config.model == "gpt-5-mini"
    assert config.dry_run is False


def test_load_config_falla_temprano_si_faltan_variables() -> None:
    with pytest.raises(ConfigError, match="GITHUB_TOKEN"):
        load_config({"ISSUE_NUMBER": "1"})


def test_load_config_rechaza_issue_number_no_numerico() -> None:
    with pytest.raises(ConfigError, match="entero"):
        load_config({**ENV_COMPLETO, "ISSUE_NUMBER": "abc"})


def test_build_user_prompt_incluye_issue_y_pide_test() -> None:
    prompt = build_user_prompt(3, "El redirect falla", "Al abrir /abc devuelve 500")
    assert "#3" in prompt
    assert "El redirect falla" in prompt
    assert "Al abrir /abc devuelve 500" in prompt
    assert "pytest" in prompt
    assert "Clasificación" in prompt


def test_build_user_prompt_maneja_issue_sin_descripcion() -> None:
    prompt = build_user_prompt(4, "Título", "")
    assert "no tiene descripción" in prompt


def test_system_prompt_pide_espanol_y_markdown() -> None:
    assert "español" in SYSTEM_PROMPT
    assert "Markdown" in SYSTEM_PROMPT


def test_format_comment_incluye_nota_de_ia() -> None:
    comment = format_comment("análisis")
    assert comment.startswith("análisis")
    assert AI_NOTICE in comment


def test_analyze_issue_envia_el_issue_al_modelo() -> None:
    fake = FakeOpenAI(text="## Clasificación\nbug")
    resultado = analyze_issue(fake, "gpt-5-mini", {"number": 7, "title": "t", "body": "b"})
    assert resultado == "## Clasificación\nbug"
    assert fake.requests[0]["model"] == "gpt-5-mini"
    assert fake.requests[0]["messages"][0]["role"] == "system"
    assert "#7" in fake.requests[0]["messages"][1]["content"]


def test_analyze_issue_falla_si_el_modelo_rechaza() -> None:
    fake = FakeOpenAI(text="", refusal="no puedo ayudar con eso")
    with pytest.raises(RuntimeError, match="rechazó"):
        analyze_issue(fake, "gpt-5-mini", {"number": 7, "title": "t", "body": "b"})


def test_analyze_issue_falla_si_respuesta_vacia() -> None:
    fake = FakeOpenAI(text="  ")
    with pytest.raises(RuntimeError, match="vacía"):
        analyze_issue(fake, "gpt-5-mini", {"number": 7, "title": "t", "body": "b"})


def _github_con_respuestas(handler: Any) -> GitHubClient:
    return GitHubClient("gh-token", "usuario/repo", transport=httpx.MockTransport(handler))


def test_github_client_lee_issue_y_comenta() -> None:
    peticiones: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        peticiones.append(request)
        if request.method == "GET":
            return httpx.Response(200, json={"number": 7, "title": "t", "body": "b"})
        return httpx.Response(201, json={"id": 1})

    github = _github_con_respuestas(handler)
    issue = github.get_issue(7)
    assert issue["title"] == "t"
    github.create_comment(7, "hola")
    github.close()
    assert peticiones[0].url.path == "/repos/usuario/repo/issues/7"
    assert peticiones[0].headers["authorization"] == "Bearer gh-token"
    assert peticiones[1].method == "POST"


def test_github_client_propaga_errores_http() -> None:
    github = _github_con_respuestas(lambda request: httpx.Response(404))
    with pytest.raises(httpx.HTTPStatusError):
        github.get_issue(999)
    github.close()


def test_run_en_dry_run_no_comenta() -> None:
    comentarios: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            comentarios.append(request.content.decode())
            return httpx.Response(201, json={"id": 1})
        return httpx.Response(200, json={"number": 7, "title": "t", "body": "b"})

    comment = run(_config(dry_run=True), _github_con_respuestas(handler), FakeOpenAI())
    assert AI_NOTICE in comment
    assert comentarios == []


def test_run_publica_el_comentario() -> None:
    comentarios: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            comentarios.append(request.content.decode())
            return httpx.Response(201, json={"id": 1})
        return httpx.Response(200, json={"number": 7, "title": "t", "body": "b"})

    run(_config(dry_run=False), _github_con_respuestas(handler), FakeOpenAI())
    assert len(comentarios) == 1
    assert "an\\u00e1lisis del issue" in comentarios[0] or "análisis del issue" in comentarios[0]


def test_run_ignora_pull_requests() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"number": 7, "title": "t", "body": "b", "pull_request": {}}
        )

    comment = run(_config(), _github_con_respuestas(handler), FakeOpenAI())
    assert comment == ""


class FakeGitHub:
    def __init__(self, issue: dict[str, Any] | Exception) -> None:
        self._issue = issue
        self.comentarios: list[str] = []
        self.cerrado = False

    def get_issue(self, number: int) -> dict[str, Any]:
        if isinstance(self._issue, Exception):
            raise self._issue
        return self._issue

    def create_comment(self, number: int, body: str) -> dict[str, Any]:
        self.comentarios.append(body)
        return {"id": 1}

    def close(self) -> None:
        self.cerrado = True


def _preparar_main(
    monkeypatch: pytest.MonkeyPatch, github: FakeGitHub, env_extra: dict[str, str] | None = None
) -> None:
    for clave, valor in {**ENV_COMPLETO, **(env_extra or {})}.items():
        monkeypatch.setenv(clave, valor)
    monkeypatch.setattr(issue_agent, "GitHubClient", lambda token, repository: github)
    monkeypatch.setattr(issue_agent, "OpenAI", lambda api_key: FakeOpenAI())


def test_main_devuelve_1_sin_configuracion(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for variable in ENV_COMPLETO:
        monkeypatch.delenv(variable, raising=False)
    assert issue_agent.main() == 1
    assert "configuración inválida" in capsys.readouterr().err


def test_main_publica_comentario_y_devuelve_0(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub({"number": 7, "title": "t", "body": "b"})
    _preparar_main(monkeypatch, github)
    assert issue_agent.main() == 0
    assert len(github.comentarios) == 1
    assert github.cerrado is True
    assert AI_NOTICE in capsys.readouterr().out


def test_main_devuelve_1_si_el_agente_falla(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub(RuntimeError("github caído"))
    _preparar_main(monkeypatch, github)
    assert issue_agent.main() == 1
    assert "el agente falló" in capsys.readouterr().err
    assert github.cerrado is True


def test_main_con_pull_request_devuelve_0_sin_comentar(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub({"number": 7, "title": "t", "body": "b", "pull_request": {}})
    _preparar_main(monkeypatch, github)
    assert issue_agent.main() == 0
    assert github.comentarios == []
    assert "pull request" in capsys.readouterr().out
