"""Interface de linha de comando do RH — Assistente de Candidaturas."""

from __future__ import annotations

import argparse
import logging
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from candidato import __version__
from candidato.busca import buscar_vagas
from candidato.gerador import gerar_carta, gerar_curriculo, gerar_email
from candidato.matcher import ranquear
from candidato.perfil import Perfil, carregar_perfil, entrevistar, salvar_perfil

logger = logging.getLogger("candidato")

BANNER = f"""\
==============================================
 RH — Assistente de Candidaturas (v{__version__})
==============================================
"""


def _configurar_logging(verboso: bool = False) -> None:
    nivel = logging.DEBUG if verboso else logging.INFO
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _slugificar(texto: str) -> str:
    """Converte um texto em um slug simples (minúsculas, sem acentos, com hífens)."""
    if not texto:
        return "sem-nome"
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", sem_acento).strip("-").lower()
    return slug or "sem-nome"


def _imprimir_tabela_vagas(vagas: list[dict[str, Any]]) -> None:
    if not vagas:
        print("Nenhuma vaga encontrada.")
        return
    print(f"\n{'Título':<40} {'Empresa':<25} {'Local':<20} URL")
    print("-" * 120)
    for vaga in vagas:
        titulo = (vaga.get("titulo") or "")[:38]
        empresa = (vaga.get("empresa") or "")[:23]
        local = (vaga.get("localizacao") or "")[:18]
        url = vaga.get("url") or ""
        print(f"{titulo:<40} {empresa:<25} {local:<20} {url}")


def _imprimir_ranking(ranking: list[dict[str, Any]], top: int) -> None:
    if not ranking:
        print("Nenhuma vaga encontrada para avaliar.")
        return
    for i, item in enumerate(ranking[:top], start=1):
        vaga = item["vaga"]
        avaliacao = item["avaliacao"]
        print(f"\n#{i} — Score: {avaliacao['score']}/100")
        print(f"  Título: {vaga.get('titulo')}")
        print(f"  Empresa: {vaga.get('empresa')}")
        print(f"  Local: {vaga.get('localizacao')} | Remoto: {'sim' if vaga.get('remoto') else 'não'}")
        print(f"  URL: {vaga.get('url')}")
        if avaliacao.get("motivos"):
            print("  Motivos:")
            for motivo in avaliacao["motivos"]:
                print(f"    - {motivo}")


def _termo_padrao_do_perfil(perfil: Perfil) -> str:
    """Deriva um termo de busca padrão a partir do perfil."""
    if perfil.palavras_chave_busca:
        return perfil.palavras_chave_busca[0]
    return perfil.titulo_desejado or ""


# ---------------------------------------------------------------------------
# Subcomandos
# ---------------------------------------------------------------------------


def _cmd_entrevista(args: argparse.Namespace) -> int:
    perfil = entrevistar()
    salvar_perfil(perfil, args.saida)
    print(f"\nPerfil salvo em: {Path(args.saida).resolve()}")
    return 0


def _cmd_buscar(args: argparse.Namespace) -> int:
    print(f"Buscando vagas para '{args.termo}' (remoto={not args.presencial})...")
    vagas = buscar_vagas(args.termo, remoto=not args.presencial, limite=args.limite)
    if not vagas:
        print(
            "\nNenhuma vaga encontrada. Isso pode indicar que a rede está "
            "indisponível ou que as fontes públicas não retornaram resultados "
            "para este termo. Tente outro termo ou verifique sua conexão."
        )
        return 0
    print(f"\n{len(vagas)} vaga(s) encontrada(s):")
    _imprimir_tabela_vagas(vagas)
    return 0


def _cmd_avaliar(args: argparse.Namespace) -> int:
    try:
        perfil = carregar_perfil(args.perfil)
    except FileNotFoundError:
        print(
            f"Perfil não encontrado em '{args.perfil}'. Rode "
            f"'python -m candidato entrevista' primeiro, ou informe --perfil."
        )
        return 1

    print(f"Buscando vagas para '{args.termo}'...")
    vagas = buscar_vagas(args.termo, remoto=perfil.pretensao_remota, limite=30)
    if not vagas:
        print("\nNenhuma vaga encontrada para avaliar (fontes indisponíveis ou sem resultados).")
        return 0

    ranking = ranquear(perfil, vagas)
    print(f"\nTop {min(args.top, len(ranking))} vaga(s) mais compatíveis:")
    _imprimir_ranking(ranking, args.top)
    return 0


def _cmd_rodar(args: argparse.Namespace) -> int:
    print(BANNER)

    caminho_perfil = Path(args.perfil)
    if caminho_perfil.exists():
        logger.info("Carregando perfil existente de %s", caminho_perfil)
        perfil = carregar_perfil(str(caminho_perfil))
    else:
        logger.info("Perfil não encontrado; iniciando entrevista.")
        perfil = entrevistar()
        salvar_perfil(perfil, str(caminho_perfil))

    termo = args.termo or _termo_padrao_do_perfil(perfil)
    if not termo:
        print(
            "Não foi possível determinar um termo de busca (perfil sem "
            "título/palavras-chave e --termo não informado)."
        )
        return 1

    print(f"\nBuscando vagas para '{termo}'...")
    vagas = buscar_vagas(termo, remoto=perfil.pretensao_remota, limite=30)
    if not vagas:
        print(
            "\nNenhuma vaga encontrada (fontes públicas indisponíveis ou sem "
            "resultados para este termo). Encerrando."
        )
        return 0

    ranking = ranquear(perfil, vagas)
    top_n = min(args.top, len(ranking))
    print(f"\n{len(vagas)} vaga(s) encontrada(s). Gerando materiais para as {top_n} mais compatíveis...")

    saida_dir = Path(args.saida_dir)
    saida_dir.mkdir(parents=True, exist_ok=True)

    linhas_relatorio = [
        "# Relatório de candidaturas — RH Assistente\n",
        f"Perfil: {perfil.nome} | Termo de busca: {termo}\n",
        "| # | Score | Título | Empresa | Local | Pasta |",
        "|---|-------|--------|---------|-------|-------|",
    ]

    resumos = []
    for i, item in enumerate(ranking[:top_n], start=1):
        vaga = item["vaga"]
        avaliacao = item["avaliacao"]

        slug_empresa = _slugificar(vaga.get("empresa") or "empresa")
        slug_titulo = _slugificar(vaga.get("titulo") or "vaga")
        pasta_vaga = saida_dir / f"{slug_empresa}_{slug_titulo}"
        pasta_vaga.mkdir(parents=True, exist_ok=True)

        curriculo = gerar_curriculo(perfil, vaga, avaliacao)
        carta = gerar_carta(perfil, vaga, avaliacao)
        email = gerar_email(perfil, vaga, avaliacao)

        (pasta_vaga / "curriculo.md").write_text(curriculo, encoding="utf-8")
        (pasta_vaga / "carta.md").write_text(carta, encoding="utf-8")
        (pasta_vaga / "email.txt").write_text(email, encoding="utf-8")

        linhas_relatorio.append(
            f"| {i} | {avaliacao['score']} | {vaga.get('titulo')} | "
            f"{vaga.get('empresa')} | {vaga.get('localizacao')} | `{pasta_vaga.name}` |"
        )
        resumos.append((i, avaliacao["score"], vaga, pasta_vaga))
        print(f"  [{i}/{top_n}] {vaga.get('titulo')} @ {vaga.get('empresa')} (score {avaliacao['score']}) -> {pasta_vaga}")

    relatorio_path = saida_dir / "relatorio.md"
    relatorio_path.write_text("\n".join(linhas_relatorio) + "\n", encoding="utf-8")

    print(f"\nRelatório completo salvo em: {relatorio_path.resolve()}")
    print("\nResumo final:")
    for i, score, vaga, pasta_vaga in resumos:
        print(f"  #{i} [{score}/100] {vaga.get('titulo')} @ {vaga.get('empresa')} -> {pasta_vaga}")

    print(
        "\nLembrete: revise os textos gerados antes de enviar. Esta ferramenta "
        "não envia candidaturas automaticamente."
    )
    return 0


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="candidato",
        description=(
            "RH — Assistente de Candidaturas: entrevista o usuário, busca vagas "
            "em APIs públicas gratuitas, pontua compatibilidade localmente e "
            "gera currículo, carta e e-mail personalizados por vaga."
        ),
    )
    parser.add_argument(
        "--verboso", action="store_true", help="Ativa logs detalhados (nível DEBUG)."
    )
    subparsers = parser.add_subparsers(dest="comando")

    p_entrevista = subparsers.add_parser(
        "entrevista", help="Entrevista interativa para montar o perfil.json."
    )
    p_entrevista.add_argument(
        "--saida", default="perfil.json", help="Arquivo de saída (padrão: perfil.json)."
    )
    p_entrevista.set_defaults(func=_cmd_entrevista)

    p_buscar = subparsers.add_parser("buscar", help="Busca vagas e imprime uma tabela resumida.")
    p_buscar.add_argument("--termo", required=True, help="Termo de busca (ex.: 'Python developer').")
    p_buscar.add_argument("--limite", type=int, default=30, help="Número máximo de vagas (padrão: 30).")
    grupo_modalidade = p_buscar.add_mutually_exclusive_group()
    grupo_modalidade.add_argument(
        "--remoto", dest="presencial", action="store_false", help="Prioriza vagas remotas (padrão)."
    )
    grupo_modalidade.add_argument(
        "--presencial", dest="presencial", action="store_true", help="Não filtra por vagas remotas."
    )
    p_buscar.set_defaults(presencial=False, func=_cmd_buscar)

    p_avaliar = subparsers.add_parser(
        "avaliar", help="Busca vagas e mostra o ranking de compatibilidade com o perfil."
    )
    p_avaliar.add_argument("--termo", required=True, help="Termo de busca.")
    p_avaliar.add_argument("--perfil", default="perfil.json", help="Arquivo de perfil (padrão: perfil.json).")
    p_avaliar.add_argument("--top", type=int, default=10, help="Quantas vagas mostrar (padrão: 10).")
    p_avaliar.set_defaults(func=_cmd_avaliar)

    p_rodar = subparsers.add_parser(
        "rodar", help="Rotina completa: perfil + busca + ranking + geração de materiais."
    )
    p_rodar.add_argument("--termo", default=None, help="Termo de busca (padrão: derivado do perfil).")
    p_rodar.add_argument("--perfil", default="perfil.json", help="Arquivo de perfil (padrão: perfil.json).")
    p_rodar.add_argument("--top", type=int, default=5, help="Quantas vagas gerar materiais (padrão: 5).")
    p_rodar.add_argument("--saida-dir", default="saida", help="Diretório de saída (padrão: saida).")
    p_rodar.set_defaults(func=_cmd_rodar)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _criar_parser()
    args = parser.parse_args(argv)
    _configurar_logging(getattr(args, "verboso", False))

    if not getattr(args, "comando", None):
        print(BANNER)
        parser.print_help()
        return 0

    try:
        return args.func(args)
    except (EOFError, KeyboardInterrupt):
        print("\nOperação interrompida pelo usuário.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
