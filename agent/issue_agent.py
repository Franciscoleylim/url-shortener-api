import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from agent.github_client import GitHubClient
from agent.prompts import SYSTEM_PROMPT, build_user_prompt

DEFAULT_MODEL = "gpt-5-mini"

AI_NOTICE = (
    "🤖 *Este comentario fue generado automáticamente por un agente de IA "
    "([docs/AGENTE.md](../blob/main/docs/AGENTE.md)). Es una sugerencia de análisis, "
    "no una decisión del equipo: verifica el plan y el test antes de aplicarlos.*"
)


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    github_token: str
    repository: str
    issue_number: int
    openai_api_key: str
    model: str
    dry_run: bool


def load_config(env: Mapping[str, str] | None = None) -> Config:
    values: Mapping[str, str] = os.environ if env is None else env
    faltantes = [
        nombre
        for nombre in ("GITHUB_TOKEN", "GITHUB_REPOSITORY", "ISSUE_NUMBER", "OPENAI_API_KEY")
        if not values.get(nombre)
    ]
    if faltantes:
        raise ConfigError(f"faltan variables de entorno: {', '.join(faltantes)}")
    numero = values["ISSUE_NUMBER"]
    if not numero.isdigit():
        raise ConfigError(f"ISSUE_NUMBER debe ser un entero, se recibió: {numero!r}")
    return Config(
        github_token=values["GITHUB_TOKEN"],
        repository=values["GITHUB_REPOSITORY"],
        issue_number=int(numero),
        openai_api_key=values["OPENAI_API_KEY"],
        model=values.get("AGENT_MODEL", DEFAULT_MODEL),
        dry_run=values.get("DRY_RUN", "") == "1",
    )


def analyze_issue(client: OpenAI, model: str, issue: dict[str, Any]) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(
                    number=issue["number"],
                    title=issue.get("title", ""),
                    body=issue.get("body") or "",
                ),
            },
        ],
    )
    message = response.choices[0].message
    if getattr(message, "refusal", None):
        raise RuntimeError(f"el modelo rechazó analizar este issue: {message.refusal}")
    text = message.content or ""
    if not text.strip():
        raise RuntimeError("el modelo devolvió una respuesta vacía")
    return text


def format_comment(analysis: str) -> str:
    return f"{analysis.strip()}\n\n---\n\n{AI_NOTICE}"


def run(config: Config, github: GitHubClient, openai_client: OpenAI) -> str:
    issue = github.get_issue(config.issue_number)
    if "pull_request" in issue:
        return ""
    comment = format_comment(analyze_issue(openai_client, config.model, issue))
    if not config.dry_run:
        github.create_comment(config.issue_number, comment)
    return comment


def main() -> int:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"configuración inválida: {exc}", file=sys.stderr)
        return 1
    github = GitHubClient(config.github_token, config.repository)
    openai_client = OpenAI(api_key=config.openai_api_key)
    try:
        comment = run(config, github, openai_client)
    except Exception as exc:
        print(f"el agente falló: {exc}", file=sys.stderr)
        return 1
    finally:
        github.close()
    if not comment:
        print("el número recibido es un pull request, no un issue; no se comenta")
        return 0
    print(comment)
    return 0


if __name__ == "__main__":
    sys.exit(main())
