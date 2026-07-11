"""Modelo de dados do perfil profissional e entrevista interativa.

Este módulo define a dataclass :class:`Perfil`, funções de (des)serialização
em JSON e a função :func:`entrevistar`, que conduz uma entrevista interativa
em português no terminal para montar o perfil do usuário.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class Perfil:
    """Perfil profissional do candidato."""

    nome: str = ""
    email: str = ""
    telefone: str = ""
    localizacao: str = ""
    titulo_desejado: str = ""
    anos_experiencia: int = 0
    habilidades: list[str] = field(default_factory=list)
    idiomas: list[str] = field(default_factory=list)
    experiencias: list[dict[str, str]] = field(default_factory=list)
    formacao: list[dict[str, str]] = field(default_factory=list)
    objetivo: str = ""
    pretensao_remota: bool = True
    palavras_chave_busca: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Converte o perfil em um dicionário simples (serializável em JSON)."""
        return asdict(self)

    @classmethod
    def from_dict(cls, dados: dict[str, Any]) -> "Perfil":
        """Cria um :class:`Perfil` a partir de um dicionário.

        Campos desconhecidos são ignorados; campos ausentes recebem o valor
        padrão da dataclass.
        """
        campos_validos = {f for f in cls.__dataclass_fields__}
        filtrado = {k: v for k, v in dados.items() if k in campos_validos}
        return cls(**filtrado)


def salvar_perfil(perfil: Perfil, caminho: str = "perfil.json") -> None:
    """Salva o perfil em um arquivo JSON (utf-8, legível para humanos)."""
    caminho_path = Path(caminho)
    caminho_path.write_text(
        json.dumps(perfil.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Perfil salvo em %s", caminho_path.resolve())


def carregar_perfil(caminho: str = "perfil.json") -> Perfil:
    """Carrega um perfil a partir de um arquivo JSON.

    Levanta ``FileNotFoundError`` se o arquivo não existir.
    """
    caminho_path = Path(caminho)
    dados = json.loads(caminho_path.read_text(encoding="utf-8"))
    return Perfil.from_dict(dados)


# ---------------------------------------------------------------------------
# Entrevista interativa
# ---------------------------------------------------------------------------


def _perguntar(prompt: str, obrigatorio: bool = False, exemplo: str | None = None) -> str:
    """Faz uma pergunta simples via input(), com exemplo opcional.

    Re-pergunta enquanto ``obrigatorio`` for True e a resposta vier vazia.
    """
    texto = prompt
    if exemplo:
        texto += f" (ex.: {exemplo})"
    texto += ": "
    while True:
        resposta = input(texto).strip()
        if resposta or not obrigatorio:
            return resposta
        print("  -> Este campo é obrigatório. Por favor, preencha.")


def _perguntar_lista(prompt: str, exemplo: str | None = None) -> list[str]:
    """Pergunta uma lista de itens separados por vírgula."""
    texto = prompt + " (separe por vírgula)"
    if exemplo:
        texto += f" (ex.: {exemplo})"
    texto += ": "
    resposta = input(texto).strip()
    if not resposta:
        return []
    return [item.strip() for item in resposta.split(",") if item.strip()]


def _perguntar_sim_nao(prompt: str, padrao: bool = True) -> bool:
    """Pergunta sim/não, aceitando s/n/sim/não. Enter aceita o padrão."""
    sufixo = "[S/n]" if padrao else "[s/N]"
    while True:
        resposta = input(f"{prompt} {sufixo}: ").strip().lower()
        if not resposta:
            return padrao
        if resposta in ("s", "sim", "y", "yes"):
            return True
        if resposta in ("n", "nao", "não", "no"):
            return False
        print("  -> Responda com 's' (sim) ou 'n' (não).")


def _perguntar_int(prompt: str, padrao: int = 0) -> int:
    """Pergunta um número inteiro, aceitando Enter para usar o padrão."""
    while True:
        resposta = input(f"{prompt} [{padrao}]: ").strip()
        if not resposta:
            return padrao
        try:
            return int(resposta)
        except ValueError:
            print("  -> Digite um número inteiro válido.")


def _coletar_experiencias() -> list[dict[str, str]]:
    """Coleta uma ou mais experiências profissionais do usuário."""
    print("\n--- Experiências profissionais ---")
    quantidade = _perguntar_int("Quantas experiências profissionais você quer cadastrar?", padrao=0)
    experiencias: list[dict[str, str]] = []
    for i in range(quantidade):
        print(f"\nExperiência {i + 1} de {quantidade}:")
        empresa = _perguntar("  Empresa", exemplo="Acme Ltda")
        cargo = _perguntar("  Cargo", exemplo="Desenvolvedor(a) Backend")
        periodo = _perguntar("  Período", exemplo="jan/2021 - atual")
        descricao = _perguntar(
            "  Descrição (principais atividades e resultados)",
            exemplo="Desenvolvi APIs REST em Python, reduzi tempo de deploy em 30%",
        )
        experiencias.append(
            {
                "empresa": empresa,
                "cargo": cargo,
                "periodo": periodo,
                "descricao": descricao,
            }
        )
    return experiencias


def _coletar_formacao() -> list[dict[str, str]]:
    """Coleta uma ou mais formações acadêmicas do usuário."""
    print("\n--- Formação acadêmica ---")
    quantidade = _perguntar_int("Quantas formações você quer cadastrar?", padrao=0)
    formacoes: list[dict[str, str]] = []
    for i in range(quantidade):
        print(f"\nFormação {i + 1} de {quantidade}:")
        curso = _perguntar("  Curso", exemplo="Bacharelado em Ciência da Computação")
        instituicao = _perguntar("  Instituição", exemplo="Universidade Federal de Minas Gerais")
        ano = _perguntar("  Ano de conclusão (ou previsão)", exemplo="2022")
        formacoes.append({"curso": curso, "instituicao": instituicao, "ano": ano})
    return formacoes


def entrevistar() -> Perfil:
    """Conduz uma entrevista interativa em português e retorna um :class:`Perfil`.

    É robusta a ``EOFError``/``KeyboardInterrupt`` — nesses casos, imprime uma
    mensagem amigável e encerra o programa.
    """
    try:
        print("=" * 60)
        print("RH — Assistente de Candidaturas")
        print("Vamos montar o seu perfil profissional. Responda com calma;")
        print("você poderá revisar e editar o arquivo perfil.json depois.")
        print("=" * 60)

        nome = _perguntar("\nSeu nome completo", obrigatorio=True, exemplo="Maria da Silva")
        email = _perguntar("Seu e-mail", exemplo="maria.silva@email.com")
        telefone = _perguntar("Seu telefone (com DDD)", exemplo="(11) 91234-5678")
        localizacao = _perguntar("Sua cidade/estado", exemplo="São Paulo, SP")

        titulo_desejado = _perguntar(
            "\nQual título/cargo você está buscando?",
            obrigatorio=True,
            exemplo="Desenvolvedor Python Pleno",
        )
        anos_experiencia = _perguntar_int("Quantos anos de experiência você tem na área?", padrao=0)

        habilidades: list[str] = []
        while not habilidades:
            habilidades = _perguntar_lista(
                "\nQuais são suas principais habilidades técnicas?",
                exemplo="Python, Django, SQL, Docker",
            )
            if not habilidades:
                print("  -> Cadastre ao menos uma habilidade.")

        idiomas = _perguntar_lista(
            "Quais idiomas você fala e em que nível?",
            exemplo="Português (nativo), Inglês (avançado)",
        )

        experiencias = _coletar_experiencias()
        formacao = _coletar_formacao()

        objetivo = _perguntar(
            "\nEscreva um breve resumo profissional/objetivo (2-3 frases)",
            exemplo="Desenvolvedor(a) com 5 anos de experiência em backend Python...",
        )

        pretensao_remota = _perguntar_sim_nao(
            "\nVocê tem interesse em vagas remotas?", padrao=True
        )

        palavras_chave_busca = _perguntar_lista(
            "\nPalavras-chave adicionais para busca de vagas (opcional)",
            exemplo="fintech, e-commerce, startup",
        )

        perfil = Perfil(
            nome=nome,
            email=email,
            telefone=telefone,
            localizacao=localizacao,
            titulo_desejado=titulo_desejado,
            anos_experiencia=anos_experiencia,
            habilidades=habilidades,
            idiomas=idiomas,
            experiencias=experiencias,
            formacao=formacao,
            objetivo=objetivo,
            pretensao_remota=pretensao_remota,
            palavras_chave_busca=palavras_chave_busca,
        )
        print("\nPerfil montado com sucesso!")
        return perfil
    except (EOFError, KeyboardInterrupt):
        print("\n\nEntrevista interrompida pelo usuário. Nenhum dado foi salvo. Até logo!")
        raise SystemExit(1)
