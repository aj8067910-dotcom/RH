"""Busca de vagas em APIs públicas e gratuitas (sem necessidade de chave).

Fontes usadas:
- Remotive (https://remotive.com/api/remote-jobs): vagas remotas.
- Arbeitnow (https://www.arbeitnow.com/api/job-board-api): vagas diversas
  (remotas e presenciais, principalmente na Europa), usada como fonte
  adicional/fallback.

Ambas as APIs são públicas, gratuitas e não exigem autenticação. O módulo é
tolerante a falhas de rede: se uma fonte falhar, tenta a outra; se ambas
falharem, retorna uma lista vazia e registra avisos via ``logging``.
"""

from __future__ import annotations

import logging
import re
from html.parser import HTMLParser
from typing import Any

logger = logging.getLogger(__name__)

try:
    import requests

    _REQUESTS_DISPONIVEL = True
except ImportError:  # pragma: no cover - degrada graciosamente
    requests = None  # type: ignore[assignment]
    _REQUESTS_DISPONIVEL = False

USER_AGENT = "RH-AssistenteDeCandidaturas/0.1 (+https://github.com/)"
TIMEOUT = 20

_EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


class _RemovedorHTML(HTMLParser):
    """Extrai texto simples de um trecho HTML, descartando as tags."""

    def __init__(self) -> None:
        super().__init__()
        self._partes: list[str] = []

    def handle_data(self, data: str) -> None:
        self._partes.append(data)

    def texto(self) -> str:
        return " ".join(parte.strip() for parte in self._partes if parte.strip())


def _html_para_texto(html: str) -> str:
    """Remove tags HTML de uma string, retornando texto simples."""
    if not html:
        return ""
    try:
        removedor = _RemovedorHTML()
        removedor.feed(html)
        texto = removedor.texto()
        return re.sub(r"\s+", " ", texto).strip()
    except Exception:  # noqa: BLE001 - nunca deve quebrar a busca
        # fallback: regex simples para remover tags
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def _extrair_email(texto: str) -> str | None:
    """Tenta extrair um e-mail de contato de um texto livre."""
    if not texto:
        return None
    match = _EMAIL_REGEX.search(texto)
    return match.group(0) if match else None


def _buscar_remotive(termo: str, limite: int) -> list[dict[str, Any]]:
    """Busca vagas na API pública da Remotive."""
    vagas: list[dict[str, Any]] = []
    if not _REQUESTS_DISPONIVEL:
        logger.warning("Biblioteca 'requests' não instalada; pulando fonte Remotive.")
        return vagas
    try:
        resposta = requests.get(
            "https://remotive.com/api/remote-jobs",
            params={"search": termo, "limit": limite},
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        resposta.raise_for_status()
        dados = resposta.json()
        for item in dados.get("jobs", [])[:limite]:
            descricao = _html_para_texto(item.get("description", ""))
            vagas.append(
                {
                    "id": f"remotive-{item.get('id')}",
                    "titulo": item.get("title", ""),
                    "empresa": item.get("company_name", ""),
                    "localizacao": item.get("candidate_required_location", ""),
                    "remoto": True,
                    "url": item.get("url", ""),
                    "descricao": descricao,
                    "email_contato": _extrair_email(descricao),
                    "fonte": "remotive",
                }
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Falha ao buscar vagas na Remotive: %s", exc)
    return vagas


def _buscar_arbeitnow(termo: str, limite: int) -> list[dict[str, Any]]:
    """Busca vagas na API pública da Arbeitnow (sem parâmetro de busca por
    termo — filtra localmente pelo título/descrição/tags)."""
    vagas: list[dict[str, Any]] = []
    if not _REQUESTS_DISPONIVEL:
        logger.warning("Biblioteca 'requests' não instalada; pulando fonte Arbeitnow.")
        return vagas
    try:
        resposta = requests.get(
            "https://www.arbeitnow.com/api/job-board-api",
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        resposta.raise_for_status()
        dados = resposta.json()
        termo_lower = termo.lower().strip()
        contagem = 0
        for item in dados.get("data", []):
            if contagem >= limite:
                break
            titulo = item.get("title", "")
            descricao_html = item.get("description", "")
            tags = " ".join(item.get("tags", []) or [])
            texto_busca = f"{titulo} {tags}".lower()
            if termo_lower and termo_lower not in texto_busca:
                continue
            descricao = _html_para_texto(descricao_html)
            vagas.append(
                {
                    "id": f"arbeitnow-{item.get('slug', contagem)}",
                    "titulo": titulo,
                    "empresa": item.get("company_name", ""),
                    "localizacao": item.get("location", ""),
                    "remoto": bool(item.get("remote", False)),
                    "url": item.get("url", ""),
                    "descricao": descricao,
                    "email_contato": _extrair_email(descricao),
                    "fonte": "arbeitnow",
                }
            )
            contagem += 1
    except Exception as exc:  # noqa: BLE001
        logger.warning("Falha ao buscar vagas na Arbeitnow: %s", exc)
    return vagas


def buscar_vagas(termo: str, remoto: bool = True, limite: int = 30) -> list[dict[str, Any]]:
    """Busca vagas em múltiplas fontes públicas e gratuitas.

    Args:
        termo: termo de busca (ex.: título do cargo, tecnologia).
        remoto: se True, prioriza/filtra vagas remotas quando aplicável.
        limite: número máximo de vagas a retornar (aproximado, por fonte).

    Returns:
        Lista de dicionários normalizados com as chaves: id, titulo, empresa,
        localizacao, remoto, url, descricao, email_contato, fonte.
        Retorna lista vazia (sem levantar exceção) se todas as fontes falharem.
    """
    if not _REQUESTS_DISPONIVEL:
        logger.error(
            "A biblioteca 'requests' não está instalada. Instale com "
            "'pip install requests' para habilitar a busca de vagas."
        )
        return []

    termo = (termo or "").strip()
    limite_por_fonte = max(1, limite)

    vagas: list[dict[str, Any]] = []
    vagas.extend(_buscar_remotive(termo, limite_por_fonte))
    vagas.extend(_buscar_arbeitnow(termo, limite_por_fonte))

    if remoto:
        vagas_remotas = [v for v in vagas if v.get("remoto")]
        # Só filtra se sobrar algo; senão mantém a lista original para não
        # esconder resultados úteis do usuário.
        if vagas_remotas:
            vagas = vagas_remotas

    if not vagas:
        logger.warning(
            "Nenhuma vaga encontrada (ou todas as fontes falharam) para o termo '%s'.",
            termo,
        )

    return vagas[:limite]
