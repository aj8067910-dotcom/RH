"""Wrapper opcional para a API da Anthropic (Claude).

Se a variável de ambiente ``ANTHROPIC_API_KEY`` não estiver definida, ou se o
pacote ``anthropic`` não estiver instalado, ou se a chamada falhar por
qualquer motivo, :func:`gerar_texto` retorna ``None`` — o chamador (módulo
``gerador``) deve então usar geração por template. Nenhuma chave é
hardcoded neste arquivo.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

MODELO_PADRAO = "claude-sonnet-5"


def disponivel() -> bool:
    """Retorna True se houver uma chave de API da Anthropic configurada."""
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def gerar_texto(
    prompt: str,
    system: str = "",
    max_tokens: int = 1500,
    model: str = MODELO_PADRAO,
) -> str | None:
    """Gera texto usando a API da Anthropic, se disponível.

    Retorna ``None`` (sem levantar exceção) se:
    - a chave de API não estiver configurada;
    - o pacote ``anthropic`` não estiver instalado;
    - a chamada à API falhar por qualquer motivo (rede, limite, etc.).

    Isso permite que o chamador sempre tenha um caminho de fallback
    (geração por template).
    """
    if not disponivel():
        logger.info("ANTHROPIC_API_KEY não configurada; usando geração por template.")
        return None

    try:
        import anthropic  # import local: só é necessário quando há chave configurada
    except ImportError:
        logger.warning(
            "Pacote 'anthropic' não está instalado; usando geração por template. "
            "Instale com 'pip install anthropic' para textos gerados por IA."
        )
        return None

    try:
        client = anthropic.Anthropic()
        mensagem = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system or None,
            messages=[{"role": "user", "content": prompt}],
        )
        partes_texto = [bloco.text for bloco in mensagem.content if getattr(bloco, "type", None) == "text"]
        texto = "\n".join(partes_texto).strip()
        return texto or None
    except Exception as exc:  # noqa: BLE001 - qualquer falha degrada para template
        logger.warning("Falha ao chamar a API da Anthropic: %s", exc)
        return None
