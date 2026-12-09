# Olist Intelligent Marketplace — protótipo multiagente

## Quer começar sem conhecer programação?

Siga o [`GUIA_USUARIO_INICIANTE.md`](GUIA_USUARIO_INICIANTE.md) para consultar os
agentes, preparar um contexto JSON e executar uma pergunta pelo PowerShell. Este
protótipo ainda não possui uma interface gráfica.

Para ver quem participa de cada etapa em texto simples, consulte
[`AGENTES_POR_ETAPA.txt`](AGENTES_POR_ETAPA.txt).

## Tese executiva

**Na Olist, a entrega influencia a avaliação, e a avaliação pode influenciar a
recompra.** O protótipo organiza especialistas para encontrar sinais nessa cadeia,
preparar recomendações rastreáveis e apoiar a decisão; não envia mensagens nem altera
pedidos.

## Mapa de agentes

O portfólio lista oito papéis: cinco especialistas, o Copiloto Executivo
(planejamento), o Agente de Relatórios Executivos (síntese final) e um Agente de
Design para Figma. Os sete primeiros participam do fluxo de análise; o agente Figma
é opcional e gera uma especificação visual e um prompt para aplicação manual. O
supervisor seleciona os especialistas pertinentes e o agente de relatórios é chamado
ao final de toda análise. O mapa de papéis está em `olist_agents.py` e pode ser
exibido com `--listar-agentes`. Metas quantitativas são definidas após baseline e
validação, não inventadas sem dados.

| Agente | Responsabilidade | KPI observado/proposto | Autonomia |
| --- | --- | --- | --- |
| Voz do Cliente | Categorizar reviews, resumir causas e sinais de satisfação | Nota média, % de notas 1–2, amostra | Sugere |
| Atendimento | Preparar resposta contextual de até 90 palavras e encaminhamento | Tempo de primeira resposta; resolução sem humano | Aprovação humana |
| Logística Preditiva | Sinalizar atrasos com datas e histórico de rota fornecido | % de atraso; avisos antes da reclamação | Sugere |
| Retenção | Identificar sinais de recompra e propor recuperação/reengajamento | Recompra em 180 dias por coorte elegível | Aprovação humana |
| Copiloto do Vendedor | Criar boletim de coaching com comparação de categoria | Vendedores abaixo do padrão; tempo de postagem | Sugere |
| Copiloto Executivo / Orquestrador | Selecionar especialistas e justificar o plano | Especialistas relevantes por pergunta | Sugere |
| Agente de Relatórios Executivos | Consolidar indicadores e pareceres em briefing estruturado | Fontes citadas e decisões revisadas | Sugere; revisão humana |
| Agente de Design para Figma | Propor telas, componentes e prompt de prototipagem | Requisitos cobertos e acessibilidade | Sugere; aplicação manual |

Retenção não rotula churn com janela insuficiente nem prepara contato sem
consentimento e oferta aprovada. O Copiloto do Vendedor não compara vendedores com
menos de 30 pedidos, e Logística não atribui atraso a vendedor ou transportadora sem
evidência.

O Agente de Relatórios gera um briefing estruturado para terminal ou JSON. Ainda não
formata nem exporta um documento Word de 10–20 páginas.

O Agente de Design para Figma roda com `--figma`, usando o modelo configurado para
produzir uma especificação e um prompt copiável. Ele não acessa a API do Figma nem
cria ou altera arquivos de design.

## Cobertura dos oito desafios

Em cada desafio, além dos especialistas indicados, o Copiloto Executivo planeja a
análise e o Agente de Relatórios Executivos gera o briefing final.

| Desafio do guia | Agentes principais |
| --- | --- |
| Experiência do cliente | Voz do Cliente, Atendimento, Logística |
| Eficiência logística | Logística, Copiloto do Vendedor |
| Retenção e fidelização | Retenção, Voz do Cliente, Logística |
| Análise de reviews | Voz do Cliente |
| Eficiência operacional | Copiloto do Vendedor, Atendimento, Logística |
| Automação de processos | Atendimento, Logística, Retenção |
| Apoio à tomada de decisão | Copiloto Executivo, Voz do Cliente, Logística, Retenção, Copiloto do Vendedor |
| Escalabilidade operacional | Atendimento, Logística, Retenção, Copiloto do Vendedor |

## Arquitetura conceitual

```mermaid
flowchart TD
    U[Usuário: pergunta + contexto JSON] --> V[Validação de formato]
    V --> P[Perfil local: KPIs e qualidade]
    P --> S[Copiloto Executivo: plano e seleção]
    S --> W1[Voz do Cliente]
    S --> W1L[Logística Preditiva]
    W1 --> W2[Retenção]
    W1L --> W2
    W1L --> W2A[Atendimento]
    W1 --> W2B[Copiloto do Vendedor]
    W1L --> W2B
    W1 --> R[Agente de Relatórios Executivos]
    W1L --> R
    W2 --> R
    W2A --> R
    W2B --> R
    P --> R
    R --> E[Briefing estruturado: terminal ou JSON]
    E --> H[Revisão humana]
    U --> FD[Agente de Design para Figma: opcional]
    FD --> FS[Especificação + prompt<br/>para uso manual no Figma]
    D[(customers, orders, order_items, payments,<br/>order_reviews, products, sellers, geolocation)] --> P
    D --> S
    G[Governança: dados mínimos, amostra,<br/>LGPD, limites de autonomia] -.-> V
    G -.-> R
```

Versão Mermaid separada para visualizar ou reutilizar o mapa:
[`MAPA_AGENTES_OLIST_MERMAID.md`](MAPA_AGENTES_OLIST_MERMAID.md).

Fluxo de execução: validar entrada → calcular indicadores localmente → planejar →
expandir dependências → executar especialistas independentes em paralelo por camada
→ gerar briefing com o Agente de Relatórios → revisão humana. Atendimento recebe
sinais de Logística; Retenção e Copiloto do Vendedor recebem pareceres de Voz do
Cliente e Logística. O agente de relatórios recebe os pareceres e indicadores
agregados, não a base bruta completa.

Para criar uma proposta visual separada, use `--figma "Descreva as telas desejadas"`.
Esse comando gera conteúdo para aplicação manual no Figma e não participa da análise
de pedidos.

O motivo de cada etapa, o que o usuário precisa fornecer e como interpretar os
resultados estão descritos no [`GUIA_USUARIO_INICIANTE.md`](GUIA_USUARIO_INICIANTE.md).

## Prompts estruturados

Cada `AgentSpec` contém os quatro blocos do guia:

- **a) Objetivo e problema:** propósito de negócio e dor tratada.
- **b) Contexto:** tabelas Olist e chaves extras permitidas para aquele papel.
- **c) Instrução:** tarefa, limites, regras e o prompt especializado.
- **d) Resultado esperado:** KPI, fontes, recomendações, riscos e lacunas.

Os prompts completos são versionados junto ao código em `olist_agents.py`. O schema
de saída acrescenta campos específicos para classificar reviews, alertas logísticos,
minutas de atendimento, mensagens de retenção e boletins de vendedor. Os prompts
pedem que o modelo cite fontes recebidas, não invente métricas e declare quando não há
comparação ou evidência suficiente.

## Indicadores e qualidade dos dados

`olist_analytics.py` calcula apenas o que é reproduzível a partir das tabelas
fornecidas. Inclui:

- atraso entre pedidos entregues com datas reais e estimadas válidas;
- distribuição, média e notas 1–2 de reviews, mantendo o review mais recente por pedido;
- recompra por `customer_unique_id` (não por `customer_id`);
- proxy deduplicada de pedidos com atraso, nota baixa ou cancelamento — não equivale a
  contatos reais;
- nota média dos pedidos no prazo versus atrasados, com tamanho amostral; associação
  descritiva, não causal;
- atraso por estado, vendedores com pelo menos 30 pedidos e contagem mensal de pedidos;
- cenários conservador/base/otimista de receita bruta de recompra, somente se forem
  fornecidas as premissas explícitas (`clientes_por_ano`, `ticket_medio`,
  `delta_recompra`).

Indicadores sem tabela/campos necessários ficam indisponíveis (`null`), não viram zero.
Reviews negativos com texto são amostrados de forma reproduzível (até 250); o resultado
indica a população elegível e recomenda validar manualmente até 30 casos. O protótipo
não calcula a concordância manual automaticamente. O business case é receita bruta
incremental, não margem, lucro ou ROI, e não estima custos internos.

Limites que devem acompanhar qualquer análise: o guia descreve o dataset Olist como
histórico de 2016–2018; confirme as datas reais carregadas e trate meses das bordas como
potencialmente parciais. O dataset não contém custos internos nem contatos reais de
atendimento; não há dados de transportadora para atribuir responsabilidade. Não
apresente benchmarks citados no guia como resultados calculados.

## Entrada, execução e privacidade

O contexto é um objeto JSON com tabelas como listas de registros; envie apenas as
tabelas e registros relevantes para a pergunta. Pode conter também chaves explícitas
como `order_id`, `customer_unique_id`, `seller_id`, `mensagem_cliente`,
`taxas_atraso_por_rota`, `oferta_aprovada`, `consentimento_marketing`, `painel` e
`premissas_business_case`. Cada especialista tem limite de contexto; reduza o recorte
se o programa informar que a entrada excedeu o limite.

Os valores de `premissas_business_case` no exemplo abaixo são fictícios e servem
somente para demonstrar o formato; substitua-os por premissas aprovadas ou remova esse
bloco.

```json
{
  "orders": [
    {
      "order_id": "pedido-001",
      "customer_id": "cliente-anonimizado",
      "order_status": "delivered",
      "order_purchase_timestamp": "2018-01-01",
      "order_delivered_customer_date": "2018-01-10",
      "order_estimated_delivery_date": "2018-01-08"
    }
  ],
  "customers": [
    {
      "customer_id": "cliente-anonimizado",
      "customer_unique_id": "cliente-unico-anonimizado"
    }
  ],
  "premissas_business_case": {
    "clientes_por_ano": 1000,
    "ticket_medio": 200,
    "delta_recompra": {
      "conservador": 0.01,
      "base": 0.02,
      "otimista": 0.03
    }
  }
}
```

No PowerShell:

```powershell
$env:OPENAI_API_KEY = "sua-chave"
.\.venv\Scripts\python.exe main.py --listar-agentes
.\.venv\Scripts\python.exe main.py --pergunta "Quais pedidos entregues atrasaram?" --contexto dados.json
.\.venv\Scripts\python.exe main.py --pergunta "Resuma os motivos das notas baixas" --contexto dados.json --json
.\.venv\Scripts\python.exe main.py --figma "Crie um painel executivo para acompanhar os agentes Olist"
```

`--figma` gera uma especificação e um prompt para copiar manualmente no Figma. Requer
`OPENAI_API_KEY`, mas não requer token nem conexão com a API do Figma.

Use Python 3.10+ e as dependências já listadas em `requirements.txt`. Antes de enviar
dados ao provedor do modelo, anonimize identificadores, remova dados pessoais dos
comentários e limite o contexto aos registros necessários. A análise não escreve em
sistemas da Olist e não envia respostas, alertas, campanhas ou boletins.

## Próximas fases e entregáveis executivos

- **Fase 2:** detalhar jornadas antes/depois de Voz do Cliente e Atendimento.
- **Fase 3:** prototipar estes dois agentes em ferramenta no-code e validar amostra.
- **Fase 4:** conectar o efeito cascata Logística → Atendimento → Retenção.
- **Fase 5:** definir comitê, métricas de escala e níveis de autonomia.

Este repositório entrega o protótipo e seus prompts; o relatório diagramado de 10–20
páginas e o vídeo de até cinco minutos continuam sendo entregáveis de comunicação
executiva, não artefatos gerados automaticamente pelo código.
