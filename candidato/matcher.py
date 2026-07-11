"""Pontuação local (offline) de compatibilidade entre perfil e vaga.

Nenhuma função deste módulo depende de rede ou de API paga: tudo é feito com
normalização de texto e contagem de termos.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Any

from candidato.perfil import Perfil

logger = logging.getLogger(__name__)

_TOKEN_REGEX = re.compile(r"[a-z0-9+#.]+")


def _normalizar(texto: str) -> str:
    """Minúsculas e sem acentos."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.lower()


def _tokenizar(texto: str) -> set[str]:
    """Tokeniza um texto normalizado em um conjunto de palavras."""
    return set(_TOKEN_REGEX.findall(_normalizar(texto)))


def _termos_perfil(perfil: Perfil) -> list[str]:
    """Reúne os termos relevantes do perfil (habilidades, título, palavras-chave,
    idiomas), sem duplicatas, preservando a ordem original de inserção."""
    termos: list[str] = []
    vistos: set[str] = set()
    for origem in (
        perfil.habilidades,
        [perfil.titulo_desejado] if perfil.titulo_desejado else [],
        perfil.palavras_chave_busca,
        perfil.idiomas,
    ):
        for termo in origem:
            termo_norm = _normalizar(termo).strip()
            if termo_norm and termo_norm not in vistos:
                vistos.add(termo_norm)
                termos.append(termo)
    return termos


def pontuar(perfil: Perfil, vaga: dict[str, Any]) -> dict[str, Any]:
    """Calcula o score de compatibilidade (0-100) entre um perfil e uma vaga.

    Retorna um dicionário com:
        score: inteiro de 0 a 100.
        motivos: lista de frases curtas em português explicando o score.
        habilidades_presentes: habilidades do perfil encontradas na vaga.
        habilidades_faltantes: habilidades do perfil não encontradas na vaga.
    """
    titulo_vaga = vaga.get("titulo", "") or ""
    descricao_vaga = vaga.get("descricao", "") or ""

    tokens_titulo = _tokenizar(titulo_vaga)
    tokens_descricao = _tokenizar(descricao_vaga)
    tokens_vaga_completa = tokens_titulo | tokens_descricao
    texto_vaga_normalizado = _normalizar(f"{titulo_vaga} {descricao_vaga}")

    termos_perfil = _termos_perfil(perfil)

    # --- pontuação por presença de termos (peso maior no título) ---
    pontos_titulo = 0
    pontos_descricao = 0
    termos_no_titulo: list[str] = []
    termos_na_descricao: list[str] = []

    for termo in termos_perfil:
        termo_tokens = _tokenizar(termo)
        if not termo_tokens:
            continue
        # considera "presente" se todos os tokens do termo aparecem, ou se o
        # termo (como substring normalizada) aparece diretamente — cobre
        # termos compostos como "ciência de dados".
        termo_norm = _normalizar(termo).strip()
        presente_titulo = termo_tokens.issubset(tokens_titulo) or (
            termo_norm and termo_norm in _normalizar(titulo_vaga)
        )
        presente_descricao = termo_tokens.issubset(tokens_vaga_completa) or (
            termo_norm and termo_norm in texto_vaga_normalizado
        )
        if presente_titulo:
            pontos_titulo += 1
            termos_no_titulo.append(termo)
        elif presente_descricao:
            pontos_descricao += 1
            termos_na_descricao.append(termo)

    total_termos = max(len(termos_perfil), 1)

    # peso: título vale 2x mais que aparecer só na descrição
    pontuacao_bruta = (pontos_titulo * 2) + (pontos_descricao * 1)
    pontuacao_maxima_possivel = total_termos * 2
    score_termos = (pontuacao_bruta / pontuacao_maxima_possivel) * 100 if pontuacao_maxima_possivel else 0

    # --- bônus por modalidade remota, se o perfil quiser remoto ---
    bonus_remoto = 0
    if perfil.pretensao_remota and vaga.get("remoto"):
        bonus_remoto = 8

    # --- bônus por anos de experiência mencionados coerentemente ---
    # heurística simples: se a descrição menciona "X anos" e X <= anos do
    # perfil (+2 de folga), soma um pequeno bônus; se exige muito mais, penaliza.
    bonus_experiencia = 0
    match_anos = re.search(r"(\d{1,2})\s*\+?\s*anos?", texto_vaga_normalizado)
    if match_anos:
        anos_exigidos = int(match_anos.group(1))
        if perfil.anos_experiencia >= anos_exigidos:
            bonus_experiencia = 5
        elif anos_exigidos - perfil.anos_experiencia <= 1:
            bonus_experiencia = 0
        else:
            bonus_experiencia = -10

    score = score_termos + bonus_remoto + bonus_experiencia
    score = max(0, min(100, round(score)))

    # --- habilidades presentes/faltantes (comparação direta com o texto da vaga) ---
    habilidades_presentes: list[str] = []
    habilidades_faltantes: list[str] = []
    for habilidade in perfil.habilidades:
        habilidade_norm = _normalizar(habilidade).strip()
        if not habilidade_norm:
            continue
        if habilidade_norm in texto_vaga_normalizado:
            habilidades_presentes.append(habilidade)
        else:
            habilidades_faltantes.append(habilidade)

    # --- motivos em português ---
    motivos: list[str] = []
    if termos_no_titulo:
        motivos.append(
            "O título da vaga menciona: " + ", ".join(termos_no_titulo[:5]) + "."
        )
    if termos_na_descricao:
        motivos.append(
            "A descrição da vaga menciona: " + ", ".join(termos_na_descricao[:5]) + "."
        )
    if not termos_no_titulo and not termos_na_descricao:
        motivos.append("Poucos termos do seu perfil aparecem nesta vaga.")
    if bonus_remoto:
        motivos.append("A vaga é remota, como você prefere.")
    if bonus_experiencia > 0:
        motivos.append("Sua experiência atende ao que a vaga exige.")
    elif bonus_experiencia < 0:
        motivos.append("A vaga parece exigir mais anos de experiência do que você tem.")
    if habilidades_faltantes:
        motivos.append(
            "Habilidades não encontradas na vaga: " + ", ".join(habilidades_faltantes[:5]) + "."
        )

    return {
        "score": score,
        "motivos": motivos,
        "habilidades_presentes": habilidades_presentes,
        "habilidades_faltantes": habilidades_faltantes,
    }


def ranquear(perfil: Perfil, vagas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pontua e ordena uma lista de vagas por compatibilidade decrescente.

    Retorna uma lista de dicionários ``{"vaga": ..., "avaliacao": ...}``.
    """
    resultado = []
    for vaga in vagas:
        avaliacao = pontuar(perfil, vaga)
        resultado.append({"vaga": vaga, "avaliacao": avaliacao})
    resultado.sort(key=lambda item: item["avaliacao"]["score"], reverse=True)
    return resultado
