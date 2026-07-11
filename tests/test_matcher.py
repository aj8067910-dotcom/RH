"""Testes do matcher (pontuação local, sem dependência de rede)."""

from candidato.matcher import pontuar, ranquear
from candidato.perfil import Perfil


def _perfil_exemplo() -> Perfil:
    return Perfil(
        nome="Juliana Ferreira Santos",
        email="juliana@email.com",
        telefone="(31) 98765-4321",
        localizacao="Belo Horizonte, MG",
        titulo_desejado="Desenvolvedora Python Pleno",
        anos_experiencia=4,
        habilidades=["Python", "Django", "FastAPI", "PostgreSQL", "Docker"],
        idiomas=["Português (nativo)", "Inglês (avançado)"],
        experiencias=[
            {
                "empresa": "TechNova",
                "cargo": "Desenvolvedora Backend Pleno",
                "periodo": "2022-atual",
                "descricao": "APIs REST em Python/Django",
            }
        ],
        formacao=[
            {"curso": "Ciência da Computação", "instituicao": "UFMG", "ano": "2019"}
        ],
        objetivo="Desenvolvedora Python back-end.",
        pretensao_remota=True,
        palavras_chave_busca=["Python developer", "backend"],
    )


def _vaga_compativel() -> dict:
    return {
        "id": "vaga-1",
        "titulo": "Desenvolvedor Python Pleno (Backend)",
        "empresa": "Acme Corp",
        "localizacao": "Remoto",
        "remoto": True,
        "url": "https://exemplo.com/vaga-1",
        "descricao": (
            "Buscamos um(a) desenvolvedor(a) Python com experiência em Django, "
            "FastAPI, PostgreSQL e Docker. Requisito: 3+ anos de experiência com "
            "back-end e APIs REST."
        ),
        "email_contato": "vagas@acme.com",
        "fonte": "teste",
    }


def _vaga_incompativel() -> dict:
    return {
        "id": "vaga-2",
        "titulo": "Designer Gráfico Sênior",
        "empresa": "Estúdio Criativo XYZ",
        "localizacao": "São Paulo, SP",
        "remoto": False,
        "url": "https://exemplo.com/vaga-2",
        "descricao": (
            "Procuramos um designer gráfico com domínio de Photoshop, Illustrator "
            "e InDesign para criação de peças publicitárias. 8 anos de experiência "
            "em agências de publicidade."
        ),
        "email_contato": None,
        "fonte": "teste",
    }


def test_vaga_compativel_pontua_mais_que_incompativel():
    perfil = _perfil_exemplo()
    vaga_boa = _vaga_compativel()
    vaga_ruim = _vaga_incompativel()

    avaliacao_boa = pontuar(perfil, vaga_boa)
    avaliacao_ruim = pontuar(perfil, vaga_ruim)

    assert avaliacao_boa["score"] > avaliacao_ruim["score"]
    assert avaliacao_boa["score"] >= 50
    assert avaliacao_ruim["score"] <= 30


def test_habilidades_presentes_e_faltantes_coerentes():
    perfil = _perfil_exemplo()
    vaga = _vaga_compativel()

    avaliacao = pontuar(perfil, vaga)

    # Python, Django, FastAPI, PostgreSQL e Docker aparecem na descrição da vaga.
    presentes = set(avaliacao["habilidades_presentes"])
    assert "Python" in presentes
    assert "Django" in presentes
    assert "Docker" in presentes

    # Nenhuma habilidade do perfil deve aparecer duplicada entre as duas listas.
    faltantes = set(avaliacao["habilidades_faltantes"])
    assert presentes.isdisjoint(faltantes)
    assert presentes | faltantes == set(perfil.habilidades)


def test_habilidades_faltantes_em_vaga_incompativel():
    perfil = _perfil_exemplo()
    vaga = _vaga_incompativel()

    avaliacao = pontuar(perfil, vaga)

    # Nenhuma das habilidades técnicas do perfil aparece na vaga de design.
    assert set(avaliacao["habilidades_faltantes"]) == set(perfil.habilidades)
    assert avaliacao["habilidades_presentes"] == []


def test_score_dentro_dos_limites():
    perfil = _perfil_exemplo()
    for vaga in (_vaga_compativel(), _vaga_incompativel()):
        avaliacao = pontuar(perfil, vaga)
        assert 0 <= avaliacao["score"] <= 100


def test_ranquear_ordena_por_score_decrescente():
    perfil = _perfil_exemplo()
    vagas = [_vaga_incompativel(), _vaga_compativel()]

    ranking = ranquear(perfil, vagas)

    assert len(ranking) == 2
    assert ranking[0]["avaliacao"]["score"] >= ranking[1]["avaliacao"]["score"]
    assert ranking[0]["vaga"]["id"] == "vaga-1"


def test_motivos_nao_vazios():
    perfil = _perfil_exemplo()
    avaliacao = pontuar(perfil, _vaga_compativel())
    assert len(avaliacao["motivos"]) > 0
    assert all(isinstance(m, str) for m in avaliacao["motivos"])
