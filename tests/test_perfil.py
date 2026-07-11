"""Testes de (des)serialização do Perfil (sem dependência de rede)."""

from pathlib import Path

from candidato.perfil import Perfil, carregar_perfil, salvar_perfil


def _perfil_exemplo() -> Perfil:
    return Perfil(
        nome="Carlos Eduardo",
        email="carlos@email.com",
        telefone="(21) 99999-0000",
        localizacao="Rio de Janeiro, RJ",
        titulo_desejado="Analista de Dados",
        anos_experiencia=2,
        habilidades=["SQL", "Python", "Power BI"],
        idiomas=["Português (nativo)"],
        experiencias=[
            {
                "empresa": "DataCorp",
                "cargo": "Analista de Dados Jr.",
                "periodo": "2022-atual",
                "descricao": "Análise de dados de vendas.",
            }
        ],
        formacao=[{"curso": "Estatística", "instituicao": "UFRJ", "ano": "2021"}],
        objetivo="Crescer como analista de dados.",
        pretensao_remota=False,
        palavras_chave_busca=["dados", "BI"],
    )


def test_to_dict_and_from_dict_roundtrip():
    perfil = _perfil_exemplo()
    dados = perfil.to_dict()
    perfil2 = Perfil.from_dict(dados)
    assert perfil == perfil2


def test_from_dict_ignora_campos_desconhecidos():
    dados = _perfil_exemplo().to_dict()
    dados["campo_que_nao_existe"] = "qualquer coisa"
    perfil = Perfil.from_dict(dados)
    assert perfil.nome == "Carlos Eduardo"


def test_from_dict_usa_padrao_para_campos_ausentes():
    perfil = Perfil.from_dict({"nome": "Só o nome"})
    assert perfil.nome == "Só o nome"
    assert perfil.habilidades == []
    assert perfil.anos_experiencia == 0
    assert perfil.pretensao_remota is True


def test_salvar_e_carregar_perfil_roundtrip(tmp_path: Path):
    perfil = _perfil_exemplo()
    caminho = tmp_path / "perfil.json"

    salvar_perfil(perfil, str(caminho))
    assert caminho.exists()

    perfil_carregado = carregar_perfil(str(caminho))
    assert perfil_carregado == perfil


def test_salvar_perfil_usa_utf8_e_nao_escapa_acentos(tmp_path: Path):
    perfil = _perfil_exemplo()
    caminho = tmp_path / "perfil.json"
    salvar_perfil(perfil, str(caminho))

    conteudo = caminho.read_text(encoding="utf-8")
    assert "Eduardo" in conteudo
    # ensure_ascii=False: acentos devem aparecer literalmente, não como \uXXXX
    assert "\\u" not in conteudo


def test_carregar_perfil_arquivo_inexistente_levanta_erro(tmp_path: Path):
    caminho = tmp_path / "nao_existe.json"
    try:
        carregar_perfil(str(caminho))
        assert False, "Deveria ter levantado FileNotFoundError"
    except FileNotFoundError:
        pass
