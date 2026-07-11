"""Geração de currículo, carta de apresentação e e-mail de candidatura.

Cada função tenta primeiro usar a API da Anthropic (via :mod:`candidato.llm`)
para produzir um texto mais elaborado e personalizado. Se a API não estiver
disponível ou a chamada falhar, um template local em markdown/texto é usado
como alternativa — sempre funcional, sem depender de rede.
"""

from __future__ import annotations

import logging
from typing import Any

from candidato import llm
from candidato.perfil import Perfil

logger = logging.getLogger(__name__)

SYSTEM_CURRICULO = (
    "Você é um especialista em RH que escreve currículos objetivos e honestos, "
    "em português do Brasil, no formato markdown. Use SOMENTE as informações "
    "fornecidas sobre o candidato — nunca invente experiências, cursos ou "
    "habilidades que não constam no perfil."
)

SYSTEM_CARTA = (
    "Você é um especialista em RH que escreve cartas de apresentação curtas, "
    "diretas e personalizadas para a empresa e a vaga em questão, em português "
    "do Brasil. Use SOMENTE as informações fornecidas sobre o candidato — "
    "nunca invente experiências ou qualificações."
)

SYSTEM_EMAIL = (
    "Você é um especialista em RH que escreve rascunhos de e-mail curtos e "
    "profissionais para candidaturas a vagas de emprego, em português do "
    "Brasil."
)


def _resumo_perfil(perfil: Perfil) -> str:
    """Monta um resumo textual do perfil para uso em prompts do LLM."""
    linhas = [
        f"Nome: {perfil.nome}",
        f"E-mail: {perfil.email}",
        f"Telefone: {perfil.telefone}",
        f"Localização: {perfil.localizacao}",
        f"Título desejado: {perfil.titulo_desejado}",
        f"Anos de experiência: {perfil.anos_experiencia}",
        f"Habilidades: {', '.join(perfil.habilidades)}",
        f"Idiomas: {', '.join(perfil.idiomas)}",
        f"Objetivo/resumo: {perfil.objetivo}",
    ]
    if perfil.experiencias:
        linhas.append("Experiências profissionais:")
        for exp in perfil.experiencias:
            linhas.append(
                f"  - {exp.get('cargo', '')} na {exp.get('empresa', '')} "
                f"({exp.get('periodo', '')}): {exp.get('descricao', '')}"
            )
    if perfil.formacao:
        linhas.append("Formação acadêmica:")
        for form in perfil.formacao:
            linhas.append(
                f"  - {form.get('curso', '')} — {form.get('instituicao', '')} ({form.get('ano', '')})"
            )
    return "\n".join(linhas)


def _resumo_vaga(vaga: dict[str, Any]) -> str:
    """Monta um resumo textual da vaga para uso em prompts do LLM."""
    descricao = (vaga.get("descricao") or "")[:2000]
    return (
        f"Título: {vaga.get('titulo', '')}\n"
        f"Empresa: {vaga.get('empresa', '')}\n"
        f"Local: {vaga.get('localizacao', '')}\n"
        f"Remoto: {'sim' if vaga.get('remoto') else 'não'}\n"
        f"Descrição: {descricao}"
    )


# ---------------------------------------------------------------------------
# Currículo
# ---------------------------------------------------------------------------


def gerar_curriculo(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """Gera um currículo em markdown adaptado à vaga."""
    if llm.disponivel():
        prompt = (
            "Escreva um currículo completo em markdown para o candidato abaixo, "
            "adaptado à vaga também descrita abaixo. Destaque as habilidades do "
            "candidato que são relevantes para a vaga. Não invente nada que não "
            "esteja nos dados do candidato.\n\n"
            f"=== DADOS DO CANDIDATO ===\n{_resumo_perfil(perfil)}\n\n"
            f"=== VAGA ===\n{_resumo_vaga(vaga)}\n\n"
            f"Habilidades do candidato relevantes para esta vaga: "
            f"{', '.join(avaliacao.get('habilidades_presentes', [])) or 'nenhuma identificada automaticamente'}."
        )
        texto = llm.gerar_texto(prompt, system=SYSTEM_CURRICULO, max_tokens=2000)
        if texto:
            return texto
        logger.info("Geração de currículo via LLM indisponível; usando template.")

    return _template_curriculo(perfil, vaga, avaliacao)


def _template_curriculo(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """Currículo gerado por template local (sem depender de API)."""
    linhas: list[str] = []
    linhas.append(f"# {perfil.nome or 'Nome do Candidato'}")
    contato = " | ".join(
        parte
        for parte in [perfil.email, perfil.telefone, perfil.localizacao]
        if parte
    )
    if contato:
        linhas.append(contato)
    linhas.append("")

    linhas.append("## Resumo profissional")
    habilidades_destaque = avaliacao.get("habilidades_presentes") or perfil.habilidades[:5]
    empresa = vaga.get("empresa") or "a empresa"
    titulo_vaga = vaga.get("titulo") or perfil.titulo_desejado
    resumo = perfil.objetivo or (
        f"Profissional com {perfil.anos_experiencia} ano(s) de experiência em "
        f"{perfil.titulo_desejado or 'sua área de atuação'}."
    )
    linhas.append(resumo)
    linhas.append(
        f"\nCandidatura para a vaga de **{titulo_vaga}** em **{empresa}**, "
        f"destacando as seguintes habilidades compatíveis: "
        f"{', '.join(habilidades_destaque) if habilidades_destaque else 'ver seção de habilidades abaixo'}."
    )
    linhas.append("")

    if perfil.habilidades:
        linhas.append("## Habilidades")
        linhas.append(", ".join(perfil.habilidades))
        linhas.append("")

    if perfil.idiomas:
        linhas.append("## Idiomas")
        linhas.append(", ".join(perfil.idiomas))
        linhas.append("")

    if perfil.experiencias:
        linhas.append("## Experiência profissional")
        for exp in perfil.experiencias:
            linhas.append(f"### {exp.get('cargo', '')} — {exp.get('empresa', '')}")
            if exp.get("periodo"):
                linhas.append(f"*{exp.get('periodo')}*")
            if exp.get("descricao"):
                linhas.append(exp.get("descricao", ""))
            linhas.append("")

    if perfil.formacao:
        linhas.append("## Formação acadêmica")
        for form in perfil.formacao:
            ano = f" ({form.get('ano')})" if form.get("ano") else ""
            linhas.append(f"- {form.get('curso', '')} — {form.get('instituicao', '')}{ano}")
        linhas.append("")

    return "\n".join(linhas).strip() + "\n"


# ---------------------------------------------------------------------------
# Carta de apresentação
# ---------------------------------------------------------------------------


def gerar_carta(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """Gera uma carta de apresentação curta e personalizada."""
    if llm.disponivel():
        prompt = (
            "Escreva uma carta de apresentação curta (no máximo 4 parágrafos), "
            "em português do Brasil, personalizada para a empresa e a vaga "
            "descritas abaixo, com base apenas nos dados reais do candidato. "
            "Não invente nada.\n\n"
            f"=== DADOS DO CANDIDATO ===\n{_resumo_perfil(perfil)}\n\n"
            f"=== VAGA ===\n{_resumo_vaga(vaga)}\n"
        )
        texto = llm.gerar_texto(prompt, system=SYSTEM_CARTA, max_tokens=1200)
        if texto:
            return texto
        logger.info("Geração de carta via LLM indisponível; usando template.")

    return _template_carta(perfil, vaga, avaliacao)


def _template_carta(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """Carta de apresentação gerada por template local."""
    empresa = vaga.get("empresa") or "a empresa"
    titulo_vaga = vaga.get("titulo") or perfil.titulo_desejado
    habilidades_destaque = avaliacao.get("habilidades_presentes") or perfil.habilidades[:3]
    saudacao = "Prezados(as) recrutadores(as),"

    corpo = [
        saudacao,
        "",
        (
            f"Meu nome é {perfil.nome or '[seu nome]'} e tenho interesse na vaga de "
            f"{titulo_vaga} em {empresa}. Com {perfil.anos_experiencia} ano(s) de "
            f"experiência na área, acredito que meu perfil é compatível com o que "
            f"vocês buscam."
        ),
        "",
    ]

    if habilidades_destaque:
        corpo.append(
            "Entre minhas principais qualificações estão: "
            + ", ".join(habilidades_destaque)
            + "."
        )
        corpo.append("")

    if perfil.experiencias:
        exp_mais_recente = perfil.experiencias[0]
        corpo.append(
            f"Na {exp_mais_recente.get('empresa', 'minha experiência mais recente')}, "
            f"atuei como {exp_mais_recente.get('cargo', '')}, onde "
            f"{exp_mais_recente.get('descricao', 'contribuí com resultados relevantes para a equipe')}."
        )
        corpo.append("")

    corpo.append(
        "Fico à disposição para conversarmos e detalhar como posso contribuir "
        "com a equipe. Agradeço desde já pela atenção e oportunidade."
    )
    corpo.append("")
    corpo.append("Atenciosamente,")
    corpo.append(perfil.nome or "[seu nome]")

    return "\n".join(corpo).strip() + "\n"


# ---------------------------------------------------------------------------
# E-mail de candidatura
# ---------------------------------------------------------------------------


def gerar_email(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """Gera um rascunho de e-mail (assunto + corpo) para a candidatura."""
    if llm.disponivel():
        prompt = (
            "Escreva um rascunho curto de e-mail de candidatura (com linha de "
            "Assunto e corpo do e-mail), em português do Brasil, mencionando a "
            "vaga específica. Baseie-se apenas nos dados reais do candidato, "
            "sem inventar nada.\n\n"
            f"=== DADOS DO CANDIDATO ===\n{_resumo_perfil(perfil)}\n\n"
            f"=== VAGA ===\n{_resumo_vaga(vaga)}\n"
        )
        texto = llm.gerar_texto(prompt, system=SYSTEM_EMAIL, max_tokens=600)
        if texto:
            return texto
        logger.info("Geração de e-mail via LLM indisponível; usando template.")

    return _template_email(perfil, vaga, avaliacao)


def _template_email(perfil: Perfil, vaga: dict[str, Any], avaliacao: dict[str, Any]) -> str:
    """E-mail de candidatura gerado por template local."""
    empresa = vaga.get("empresa") or "a empresa"
    titulo_vaga = vaga.get("titulo") or perfil.titulo_desejado
    destinatario = vaga.get("email_contato") or "[e-mail de contato da empresa]"

    assunto = f"Candidatura à vaga de {titulo_vaga} — {perfil.nome or '[seu nome]'}"

    corpo = [
        f"Para: {destinatario}",
        f"Assunto: {assunto}",
        "",
        "Olá,",
        "",
        (
            f"Meu nome é {perfil.nome or '[seu nome]'} e gostaria de me candidatar "
            f"à vaga de {titulo_vaga} em {empresa}, que encontrei recentemente. "
            f"Segue em anexo meu currículo e carta de apresentação para "
            f"avaliação."
        ),
        "",
        (
            f"Tenho {perfil.anos_experiencia} ano(s) de experiência na área e "
            f"acredito que meu perfil é bastante aderente à vaga."
        ),
        "",
        "Fico à disposição para uma conversa. Agradeço desde já pela atenção.",
        "",
        "Atenciosamente,",
        perfil.nome or "[seu nome]",
        perfil.telefone or "",
        perfil.email or "",
    ]

    return "\n".join(linha for linha in corpo if linha is not None).strip() + "\n"
