# RH — Assistente de Candidaturas

Uma ferramenta de linha de comando, em português, que ajuda você a se candidatar
a vagas de forma organizada:

1. **Entrevista você** para montar um perfil profissional (`perfil.json`).
2. **Busca vagas automaticamente** na web, usando APIs públicas e gratuitas
   (Remotive e Arbeitnow) — sem necessidade de nenhuma chave de API.
3. **Pontua a compatibilidade** de cada vaga com o seu perfil, de forma
   totalmente local (sem enviar seus dados para nenhuma API externa nessa etapa).
4. **Gera currículo, carta de apresentação e e-mail** personalizados para cada
   vaga.

A ferramenta funciona **out-of-the-box**, sem nenhuma chave de API. Se você
configurar a variável de ambiente `ANTHROPIC_API_KEY`, os textos gerados
(currículo, carta e e-mail) passam a usar a API da Anthropic (Claude) para
produzir resultados mais elaborados; caso contrário, um gerador por template
local é usado — sempre funcional.

## Instalação

```bash
cd RH
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

A dependência `requests` é obrigatória (usada para buscar vagas). A
dependência `anthropic` é **opcional** — só é necessária se você quiser usar
a geração de texto com IA (ver seção abaixo).

## Como usar

Todos os comandos são executados como módulo Python:

```bash
python -m candidato --help
```

### 1. Montar seu perfil (entrevista interativa)

```bash
python -m candidato entrevista
```

Isso faz uma série de perguntas no terminal (nome, habilidades, experiências,
formação, etc.) e salva o resultado em `perfil.json`. Você pode editar esse
arquivo manualmente depois, se quiser. Veja `exemplos/perfil_exemplo.json`
para um exemplo completo do formato.

```bash
python -m candidato entrevista --saida meu_perfil.json
```

### 2. Buscar vagas

```bash
python -m candidato buscar --termo "Python developer" --limite 20
```

Imprime uma tabela resumida (título, empresa, local, link) das vagas
encontradas nas fontes públicas. Use `--presencial` para não filtrar apenas
vagas remotas.

### 3. Avaliar compatibilidade das vagas com seu perfil

```bash
python -m candidato avaliar --termo "Desenvolvedor Python" --perfil perfil.json --top 10
```

Busca vagas e mostra as `--top` mais compatíveis com o seu perfil, com o
score (0-100) e os motivos da pontuação.

### 4. Rotina completa (entrevista + busca + ranking + geração de materiais)

```bash
python -m candidato rodar --termo "Python developer" --top 5 --saida-dir saida
```

Esse é o comando mais completo:

- Se `perfil.json` não existir, roda a entrevista automaticamente e salva.
- Se `--termo` não for informado, usa as palavras-chave/título do perfil.
- Busca vagas, calcula o ranking de compatibilidade.
- Para as `--top` vagas mais compatíveis, gera currículo, carta de
  apresentação e rascunho de e-mail, salvando em:

  ```
  saida/<empresa>_<titulo-da-vaga>/curriculo.md
  saida/<empresa>_<titulo-da-vaga>/carta.md
  saida/<empresa>_<titulo-da-vaga>/email.txt
  ```

- Gera também `saida/relatorio.md`, com uma tabela resumo de todas as vagas
  processadas, seus scores e os caminhos dos materiais gerados.

## Usando a API da Anthropic (opcional)

Por padrão, a ferramenta gera todos os textos (currículo, carta, e-mail)
usando templates locais — funciona imediatamente, sem custo e sem depender
de rede para essa etapa. Se você quiser textos mais elaborados e
personalizados usando IA, configure a variável de ambiente
`ANTHROPIC_API_KEY` com uma chave válida da Anthropic:

```bash
export ANTHROPIC_API_KEY="sua-chave-aqui"
python -m candidato rodar --termo "Python developer"
```

Se a chave não estiver configurada, ou se o pacote `anthropic` não estiver
instalado, ou se a chamada à API falhar por qualquer motivo, a ferramenta
usa automaticamente o gerador por template — você nunca fica sem resultado.

## Aviso ético e limitações

- **Esta ferramenta não envia candidaturas automaticamente.** Ela gera
  rascunhos de currículo, carta de apresentação e e-mail para **você
  revisar, ajustar e enviar manualmente**. Sempre releia os textos gerados
  antes de enviar — especialmente os gerados por template, que são
  propositalmente simples, e os gerados por IA, que podem conter erros.
- A ferramenta **não faz scraping em massa** nem burla limites de uso dos
  sites de vagas; ela usa exclusivamente APIs públicas oficiais (Remotive e
  Arbeitnow), respeitando seus termos de uso.
- **Fontes de vagas limitadas:** as APIs gratuitas usadas (Remotive e
  Arbeitnow) cobrem principalmente vagas remotas e vagas na Europa/EUA. Elas
  não substituem uma busca ampla no LinkedIn, Gupy, Indeed, etc. Trate os
  resultados como um ponto de partida, não como a busca completa do mercado.
- Se a rede estiver indisponível ou as APIs públicas estiverem fora do ar, a
  busca retorna uma lista vazia com um aviso — a ferramenta não trava nem
  quebra.
- Nenhuma chave de API é armazenada ou hardcoded no código; a chave da
  Anthropic é lida exclusivamente da variável de ambiente
  `ANTHROPIC_API_KEY`.

## Estrutura do projeto

```
RH/
  candidato/
    __init__.py
    __main__.py     # python -m candidato
    cli.py           # comandos: entrevista, buscar, avaliar, rodar
    perfil.py        # dataclass Perfil + entrevista interativa
    busca.py         # busca de vagas (Remotive, Arbeitnow)
    matcher.py       # pontuação de compatibilidade (100% local)
    gerador.py       # currículo, carta e e-mail (LLM opcional + template)
    llm.py           # wrapper opcional da API da Anthropic
  exemplos/
    perfil_exemplo.json
  tests/
    test_matcher.py
    test_perfil.py
```

## Rodando os testes

```bash
pip install pytest
python -m pytest -q
```

Os testes não dependem de rede nem de chave de API.
