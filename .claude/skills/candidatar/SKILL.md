---
name: candidatar
description: Rotina completa de candidatura a vagas. Use quando o usuário quiser buscar vagas de emprego que combinem com o perfil dele e gerar currículo, carta de apresentação e e-mail personalizados por vaga. Aciona quando o usuário pedir "me candidatar", "buscar vagas", "encontrar emprego", "rodar a rotina de candidatura", ou "/candidatar".
---

# Rotina de Candidatura (RH — Assistente de Candidaturas)

Você vai conduzir, de ponta a ponta, a rotina que ajuda o usuário a se candidatar a vagas
compatíveis com o perfil dele. A ferramenta Python `candidato` (neste repositório) faz a busca
de vagas, a pontuação de compatibilidade e a geração dos materiais. Você conduz a conversa,
executa a ferramenta e apresenta os resultados de forma clara. Fale sempre em português.

Regra ética inegociável: os materiais são gerados para o usuário **revisar e enviar**. NUNCA
envie candidaturas automaticamente nem faça envio em massa. Não invente experiências, formações
ou habilidades que o usuário não tenha informado.

## Passo 1 — Garantir o perfil

Verifique se existe `perfil.json` na raiz do repositório (use Read/Bash). 

- **Se existir**: leia-o e confirme com o usuário um resumo curto ("Vou usar este perfil: X,
  título desejado Y, habilidades Z. Quer ajustar algo?").
- **Se não existir**: conduza a entrevista você mesmo, no chat (NÃO rode `python -m candidato
  entrevista`, que espera input interativo de terminal). Faça as perguntas abaixo, uma leva por
  vez, de forma acolhedora. Depois grave o arquivo `perfil.json` (JSON, utf-8, `ensure_ascii=false`,
  `indent=2`) com exatamente estes campos:
  `nome, email, telefone, localizacao, titulo_desejado, anos_experiencia (int),
  habilidades (lista), idiomas (lista), experiencias (lista de {empresa, cargo, periodo,
  descricao}), formacao (lista de {curso, instituicao, ano}), objetivo (resumo profissional),
  pretensao_remota (bool), palavras_chave_busca (lista)`.

  Perguntas da entrevista:
  1. Nome completo, e-mail, telefone e cidade/estado.
  2. Qual cargo/título você procura? Trabalha ou aceita remoto?
  3. Quantos anos de experiência na área? Conte suas experiências (empresa, cargo, período, o que fazia).
  4. Principais habilidades técnicas e ferramentas. Idiomas.
  5. Formação (curso, instituição, ano).
  6. Um resumo do seu objetivo profissional em 1–2 frases.
  7. Palavras-chave que descrevem as vagas que você quer (ex.: "python", "backend", "dados").

  Use `exemplos/perfil_exemplo.json` como referência de formato.

## Passo 2 — Definir os termos de busca

Pergunte (ou infira do perfil) o termo de busca e quantas vagas trabalhar. Bom padrão: usar
`titulo_desejado`/`palavras_chave_busca` e top 3 vagas.

## Passo 3 — Rodar a rotina completa

Execute a ferramenta via Bash a partir da raiz do repositório:

```bash
python -m candidato rodar --termo "<TERMO>" --top <N>
```

Isso busca vagas reais (APIs públicas Remotive/Arbeitnow), ranqueia por compatibilidade local e
grava em `saida/`: uma subpasta por vaga com `curriculo.md`, `carta.md`, `email.txt`, mais
`saida/relatorio.md`.

- Se a rede falhar ou a busca não voltar vagas úteis, avise o usuário e ofereça: (a) tentar
  outro termo, ou (b) o usuário colar a descrição de uma vaga específica — nesse caso você gera
  os materiais para ela usando os mesmos critérios (compatibilidade + currículo/carta/e-mail),
  seguindo o estilo dos templates da ferramenta.
- Para textos de melhor qualidade, se a variável `ANTHROPIC_API_KEY` estiver definida no
  ambiente, a ferramenta já a usa automaticamente. Não configure chaves você mesmo.

## Passo 4 — Apresentar os resultados

Leia `saida/relatorio.md` e as vagas top. Para o usuário, mostre:
- Uma tabela curta: vaga, empresa, score de compatibilidade, link.
- Para cada vaga top, os pontos fortes e as lacunas (habilidades faltantes) e onde estão os
  arquivos gerados.
- Um lembrete de que ele deve revisar o currículo/carta antes de enviar, e ajustar o que quiser.

Ofereça, ao final: refinar um currículo específico, ajustar o perfil, buscar com outro termo, ou
preparar o e-mail de uma vaga escolhida.

## Observações
- A API pública de vagas às vezes filtra mal por palavra-chave; o ranking local corrige isso.
  Se aparecerem vagas fora do tema, foque nas de maior score e diga isso ao usuário.
- Nunca faça commit/push de `perfil.json` nem da pasta `saida/` (já estão no `.gitignore`) —
  são dados pessoais do usuário.
