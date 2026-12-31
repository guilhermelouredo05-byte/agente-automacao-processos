# 🤖 Agente de Automação de Processos — Triagem Inteligente de Solicitações

▶ Demo ao vivo: https://agente-automacao-processos.onrender.com (plano gratuito — pode levar ~50s para acordar na primeira visita)

Projeto de automação com IA que faz a **triagem automática de solicitações**
(e-mails, chamados e mensagens internas) de uma empresa de crédito B2B:
classifica a área responsável, extrai os dados importantes, valida o que
está faltando, mapeia as próximas etapas do processo e prepara um rascunho
de resposta — tudo com **justificativas auditáveis** para cada decisão.

> ⚠️ Projeto demonstrativo, com dados 100% fictícios. Nenhuma resposta é
> enviada automaticamente: sempre há revisão humana antes do envio.

## O problema que ele resolve

Em áreas como **Crédito, Financeiro, Operações e Comercial**, muitas
solicitações chegam por e-mail/mensagem em texto livre. Alguém precisa ler
uma a uma, descobrir de qual área é, caçar valor/vencimento/documentos,
perceber o que faltou e responder pedindo o restante. Isso gera:

- **Retrabalho**: a solicitação volta porque faltou documento ou informação;
- **Atraso**: pedido urgente fica na fila junto com pedido comum;
- **Risco**: valor alto ou vencimento próximo passa despercebido.

Este agente automatiza essa primeira triagem em segundos e deixa para o
humano só a revisão e a decisão.

## O que ele faz

1. **Classificação automática** — área (Crédito, Financeiro, Operações,
   Comercial ou Suporte), tipo de solicitação e nível de confiança, sempre
   mostrando as palavras-chave que levaram à decisão.
2. **Prioridade com justificativa** — pontuação transparente (0–100)
   considerando urgência no texto, valor envolvido e proximidade do
   vencimento.
3. **Extração estruturada** — empresa, valor em R$, datas/vencimento,
   documentos citados e contato (e-mail/telefone/CNPJ), via regex e regras.
4. **Validação e checklist** — regras de negócio por área (ex.: crédito
   exige contrato social, balanço, DRE e faturamento) e alertas de risco
   (valor alto = alçada superior; vencimento próximo/vencido).
5. **Mapeamento do processo** — próximas etapas com responsável,
   dependência e SLA sugerido, além do **gargalo provável**.
6. **Rascunho de resposta** profissional em pt-BR, pronto para revisar e
   copiar — incluindo o pedido das informações faltantes.
7. **Histórico e auditoria** — registro das triagens da sessão com
   exportação em **JSON** e **CSV**.
8. **Camada de IA (LLM)** — com chave de LLM configurada (Groq gratuito
   ou OpenAI), o agente gera também um resumo executivo e uma sugestão
   de área, ao lado do resultado auditável das regras.

## Como rodar (1 comando)

Requer apenas **Python 3.12** (somente biblioteca padrão — sem instalar nada):

```bash
python3 run.py
```

Depois abra **http://127.0.0.1:8000** no navegador. Clique em um dos
exemplos prontos ou cole uma solicitação qualquer e aperte
**"Analisar solicitação"**.

### Ativar o modo IA (opcional)

```bash
OPENAI_API_KEY=sua-chave python3 run.py
# opcional: OPENAI_MODEL=gpt-4o-mini (padrão)
```

A chave fica só na variável de ambiente: nunca é gravada em arquivo,
log ou resposta da API. Se a chamada ao LLM falhar, o resultado por
regras é mantido e o erro é sinalizado na tela.

### Rodar os testes

```bash
python3 -m unittest discover -s tests -v
```

São **28 testes** cobrindo classificação, prioridade, extração, validação,
mapeamento de processo, rascunho, exportação e o comportamento sem LLM.

## Arquitetura

```mermaid
flowchart LR
    A[Texto da solicitação] --> B[Classificador<br/>área · tipo · prioridade]
    A --> C[Extrator<br/>empresa · valor · datas · documentos]
    B --> D[Validador<br/>checklist · alertas de risco]
    C --> D
    D --> E[Mapeamento do processo<br/>etapas · gargalo]
    D --> F[Rascunho de resposta]
    B -. opcional .-> G[LLM<br/>resumo executivo]
    E --> H[Resultado + histórico<br/>exporta JSON/CSV]
    F --> H
    G -.-> H
```

```
agente-automacao-processos/
├── run.py                  # ponto de entrada (1 comando)
├── app/
│   ├── classifier.py       # área, tipo e prioridade (regras + evidências)
│   ├── extractor.py        # empresa, valor, datas, documentos, contato
│   ├── validator.py        # checklist, faltantes e alertas de risco
│   ├── process_map.py      # etapas, responsáveis, SLA e gargalo
│   ├── responder.py        # rascunho de resposta em pt-BR
│   ├── llm.py              # modo IA opcional (urllib, sem SDK)
│   ├── exporter.py         # exportação JSON/CSV
│   ├── engine.py           # orquestra a triagem completa
│   ├── server.py           # servidor http.server + API JSON
│   └── static/index.html   # interface de página única (responsiva)
├── examples/exemplos.json  # exemplos fictícios clicáveis
└── tests/test_triagem.py   # 28 testes (unittest)
```

**API** (JSON): `GET /api/health`, `GET /api/examples`,
`POST /api/triage`, `GET /api/history`, `POST /api/export`.

## Decisões técnicas

- **Somente biblioteca padrão**: roda em qualquer máquina com Python 3.12,
  sem `pip install` — ótimo para demonstrar e para ambientes restritos.
- **Regras transparentes antes do LLM**: em processo interno (ainda mais em
  crédito/financeiro), a decisão precisa ser auditável. Cada classificação
  carrega as evidências; o LLM, quando ativo, *enriquece* — não substitui.
- **IA com auditoria**: o LLM enriquece (resumo executivo e segunda
  opinião de área); a classificação oficial continua sendo a das regras,
  com evidências.
- **Segurança**: limite de tamanho de entrada (10.000 caracteres / 64 KB de
  corpo), escape de HTML na interface (sem XSS), cabeçalhos de segurança,
  nenhum dado persistido em disco, nenhum segredo em código ou log, e
  nenhuma execução de código vindo do usuário.
- **Humano no circuito**: o agente prepara, o humano revisa e envia.

## Limitações honestas

- A classificação por palavras-chave pode errar em textos muito ambíguos
  (por isso existe o nível de confiança e o encaminhamento para triagem
  manual quando nada casa).
- A extração de empresa/valor é por padrões de texto; formatos muito fora
  do padrão podem não ser capturados.
- As regras de documentos/SLA são demonstrativas — numa empresa real,
  viriam do mapeamento oficial de cada processo.
- O histórico vive só na memória da sessão (some ao reiniciar o servidor);
  o próximo passo natural seria persistir em banco de dados.

## Próximos passos (evolução)

- Persistência em banco (SQLite/Postgres) e fila de triagens por área;
- Integração com e-mail/CRM para capturar solicitações automaticamente;
- Classificação híbrida: regras + LLM com comparação e métricas de acerto;
- Dashboard de gargalos (onde as solicitações mais travam) para melhoria
  contínua do processo.

---

## 🎤 Como explicar este projeto em 1 minuto

> "Eu criei um agente de automação de processos que faz a triagem de
> solicitações que chegam em texto livre, tipo e-mail de cliente pedindo
> aumento de limite de crédito ou confirmando um pagamento. Quando você
> cola o texto, ele classifica automaticamente qual área é responsável —
> Crédito, Financeiro, Operações, Comercial ou Suporte —, extrai os dados
> importantes, como empresa, valor e vencimento, e valida se está faltando
> alguma informação ou documento, porque é isso que mais gera retrabalho.
> Ele também calcula a prioridade com justificativa, mapeia as próximas
> etapas do processo com responsável e prazo, aponta o gargalo provável e
> já deixa um rascunho de resposta pronto pra pessoa só revisar. Fiz em
> Python só com biblioteca padrão, com regras transparentes e auditáveis e
> uma camada de LLM que gera um resumo executivo e uma segunda opinião de
> área, sem substituir a decisão auditável das regras.
> Tem 28 testes automatizados cobrindo o comportamento."

## Perguntas prováveis na entrevista (e respostas curtas)

**Por que regras e não só LLM?**
Porque em processo de crédito/financeiro a decisão precisa ser auditável e
previsível. As regras mostram o porquê de cada classificação; o LLM entra
como enriquecimento (resumo e segunda opinião), não como caixa-preta.

**Como você validou que funciona?**
Com 28 testes automatizados cobrindo classificação das 5 áreas, prioridade,
extração de valor/data/documentos, checklist, exportação e o modo sem LLM,
além de exemplos fictícios clicáveis na interface.

**E a segurança dos dados?**
Dados fictícios na demonstração, limite de tamanho de entrada, escape de
HTML contra XSS, chave de API só em variável de ambiente, nada gravado em
disco e nenhuma resposta enviada sem revisão humana.

**Como isso viraria um produto real?**
Persistindo as triagens em banco, integrando com a caixa de e-mail/CRM,
medindo acerto da classificação e usando o histórico para identificar onde
o processo mais trava — aí a automação vira melhoria contínua do processo.

**O que você faria diferente hoje?**
Adicionaria métricas de qualidade da triagem (quantas voltaram por falta de
informação antes/depois) para provar o ganho com número, não só com a tela.
