# Olist Intelligent Marketplace

## Protótipo multiagente para operações de marketplace

**Primeira vez usando o protótipo?** Consulte o
[`GUIA_USUARIO_INICIANTE.md`](GUIA_USUARIO_INICIANTE.md) para seguir os passos sem
precisar conhecer Python.

**Objetivo:** usar agentes especializados para transformar dados operacionais em
indicadores e recomendações rastreáveis para equipes da Olist. O protótipo auxilia
decisões; não envia mensagens, altera pedidos ou executa ações em sistemas externos.

## 1. Tese executiva

A experiência de entrega influencia a avaliação do cliente, e a avaliação pode estar
associada à recompra. O projeto organiza essa cadeia em agentes para sinalizar atrasos,
compreender avaliações, apoiar atendimento e sugerir oportunidades de retenção.

As relações calculadas são descritivas: não demonstram causalidade. Metas de negócio
devem ser estabelecidas depois de medir uma linha de base representativa e validar
resultados com equipes humanas.

## 2. Mapa de agentes

O catálogo reúne cinco especialistas, um Copiloto Executivo que planeja a análise,
um Agente de Relatórios Executivos que produz a síntese final e um Agente de Design
para Figma opcional: oito papéis cadastrados. O agente Figma gera especificação e
prompt para aplicação manual, sem conexão à API do Figma.

| Agente | Função | Indicadores | Autonomia |
| --- | --- | --- | --- |
| Voz do Cliente | Categoriza avaliações e resume motivos de satisfação ou insatisfação. | Nota média, avaliações 1–2 e tamanho da amostra. | Sugere. |
| Atendimento | Prepara uma minuta contextualizada e encaminhamento. | Tempo de primeira resposta e resolução sem intervenção humana. | Exige aprovação humana. |
| Logística Preditiva | Sinaliza atrasos usando datas e histórico fornecidos. | Percentual de atrasos e avisos antes de reclamações. | Sugere. |
| Retenção | Identifica sinais de recompra e prepara propostas de reengajamento. | Recompra em 180 dias por coorte elegível. | Exige aprovação humana. |
| Copiloto do Vendedor | Prepara orientação de desempenho baseada em comparações elegíveis. | Vendedores abaixo do padrão e tempo de postagem. | Sugere. |
| Copiloto Executivo | Seleciona especialistas e justifica o plano. | Especialistas relevantes por pergunta. | Sugere. |
| Agente de Relatórios Executivos | Consolida indicadores e pareceres em briefing estruturado. | Fontes citadas e decisões revisadas. | Sugere; revisão humana. |
| Agente de Design para Figma | Gera especificação visual e prompt para prototipagem manual. | Requisitos cobertos e acessibilidade. | Sugere; não altera arquivos Figma. |

Metas quantitativas de 12 meses ficam condicionadas à linha de base, à qualidade dos
dados e à validação do piloto. O sistema não deve inventar metas sem evidências.

## 3. Cobertura dos desafios

| Desafio de negócio | Agentes relacionados |
| --- | --- |
| Experiência do cliente | Voz do Cliente, Atendimento e Logística Preditiva |
| Eficiência logística | Logística Preditiva e Copiloto do Vendedor |
| Retenção e fidelização | Retenção, Voz do Cliente e Logística Preditiva |
| Análise de avaliações | Voz do Cliente |
| Eficiência operacional | Copiloto do Vendedor, Atendimento e Logística Preditiva |
| Automação de processos | Atendimento, Logística Preditiva e Retenção |
| Apoio à tomada de decisão | Copiloto Executivo e especialistas relevantes |
| Escalabilidade operacional | Atendimento, Logística Preditiva, Retenção e Copiloto do Vendedor |

Em todos os desafios, o Agente de Relatórios Executivos gera o briefing final.

## 4. Arquitetura conceitual

```mermaid
flowchart TD
    U[Usuário: pergunta e contexto JSON] --> V[Validar entrada]
    V --> P[Calcular indicadores localmente]
    P --> S[Copiloto Executivo: planejar agentes]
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
    D[(Tabelas Olist fornecidas)] --> P
    G[Governança: dados mínimos, privacidade e limites] -.-> V
    G -.-> R
```

### Fluxo de execução

1. Validar pergunta e contexto JSON.
2. Calcular indicadores reproduzíveis localmente.
3. Pedir ao Copiloto Executivo a seleção de especialistas.
4. Expandir dependências necessárias entre agentes.
5. Executar especialistas independentes em paralelo por camada.
6. Passar somente contexto autorizado e pareceres relevantes entre agentes.
7. Pedir ao Agente de Relatórios o briefing estruturado com evidências, limitações e decisões pendentes.
8. Submeter recomendações e minutas à revisão humana.

O agente Figma roda separadamente sob demanda para elaborar uma proposta visual; ele
não participa da análise de pedidos nem acessa a API do Figma.

Atendimento pode receber um parecer logístico. Retenção e Copiloto do Vendedor podem
receber contexto de Voz do Cliente e Logística. O Agente de Relatórios recebe
indicadores agregados e pareceres, em vez de encaminhar toda a base bruta. O protótipo
gera saída em terminal ou JSON e ainda não exporta um documento Word de 10–20 páginas.

## 5. Prompts e formato das respostas

Cada perfil de agente segue quatro blocos:

- **Objetivo e problema:** a finalidade de negócio e a dor que o agente trata.
- **Contexto:** tabelas e campos permitidos para aquela função.
- **Instrução:** tarefa, limites, evidências necessárias e regras de segurança.
- **Resultado esperado:** indicadores, fontes, recomendações, riscos e lacunas.

Os prompts e schemas de saída estão em [`olist_agents.py`](olist_agents.py). As
respostas estruturadas incluem campos específicos para classificações de avaliações,
alertas logísticos, minutas de atendimento, reengajamento e boletins de vendedores.
Os agentes devem citar as fontes recebidas, separar fatos de hipóteses e declarar
quando não há dados suficientes.

## 6. Indicadores e regras de dados

O módulo [`olist_analytics.py`](olist_analytics.py) calcula, quando há dados
suficientes:

- entregas atrasadas entre pedidos entregues com datas reais e estimadas válidas;
- distribuição, média e notas baixas de avaliações, usando o registro mais recente
  por pedido;
- nota média dos pedidos atrasados versus pedidos no prazo, com tamanho amostral;
- atrasos por estado, contagem mensal de pedidos e vendedores com pelo menos 30
  pedidos;
- recompra por `customer_unique_id`, para reconhecer o mesmo cliente entre pedidos;
- proxy de pedidos com atraso, nota baixa ou cancelamento, sem confundi-la com volume
  real de contatos de atendimento;
- cenários de receita bruta incremental somente quando premissas explícitas são
  fornecidas.

Indicadores sem os campos necessários são reportados como indisponíveis, não como
zero. Os cenários financeiros precisam de `clientes_por_ano`, `ticket_medio` e
`delta_recompra` nos níveis conservador, base e otimista. São estimativas de receita
bruta, não de lucro, margem ou ROI.

### Amostragem de avaliações

Avaliações negativas com texto são amostradas de forma reproduzível, com limite de
250 registros. A saída informa a população elegível e recomenda validação humana de
até 30 casos. O protótipo não calcula automaticamente a concordância entre a análise
do agente e a validação humana.

## 7. Governança, riscos e limitações

- Não preparar reengajamento sem perfil elegível e consentimento explícito.
- Não comparar individualmente vendedores com menos de 30 pedidos.
- Não gerar alertas sem pedido identificável ou conjunto explícito de pedidos em
  trânsito.
- Minutas de atendimento não são enviadas automaticamente; ações e comunicações
  exigem aprovação humana.
- Não atribuir atraso a vendedor ou transportadora sem evidência adequada.
- Anonimizar identificadores e remover dados pessoais de comentários antes de enviar
  contexto ao provedor do modelo.
- O guia descreve o conjunto histórico Olist de 2016–2018; confirmar as datas reais
  carregadas e tratar os meses de borda como potencialmente parciais.
- O conjunto não contém custos internos nem registros reais de atendimento; não
  inferir ROI nem volume real de contatos sem dados externos documentados.
- Associação entre atraso e avaliação não prova que um causa o outro.

## 8. Entrada e execução

O contexto é um objeto JSON com tabelas como listas de registros. Forneça somente
dados necessários à pergunta e campos adicionais autorizados, como `order_id`,
`customer_unique_id`, `seller_id`, `consentimento_marketing` e
`premissas_business_case`.

Exemplo mínimo:

```json
{
  "orders": [
    {
      "order_id": "pedido-001",
      "customer_id": "cliente-anonimizado",
      "order_status": "delivered",
      "order_delivered_customer_date": "2018-01-10",
      "order_estimated_delivery_date": "2018-01-08"
    }
  ],
  "customers": [
    {
      "customer_id": "cliente-anonimizado",
      "customer_unique_id": "cliente-unico-anonimizado"
    }
  ]
}
```

No PowerShell:

```powershell
$env:OPENAI_API_KEY = "sua-chave"
.\.venv\Scripts\python.exe main.py --listar-agentes
.\.venv\Scripts\python.exe main.py --pergunta "Quais pedidos entregues atrasaram?" --contexto dados.json
.\.venv\Scripts\python.exe main.py --pergunta "Resuma os motivos das notas baixas" --contexto dados.json --json
```

O projeto requer Python 3.10 ou superior e usa dependências listadas em
[`requirements.txt`](requirements.txt). A execução analítica local não altera sistemas
da Olist. A execução de análise por modelo requer `OPENAI_API_KEY` e transmite ao
provedor o contexto autorizado enviado pelo usuário.

## 9. Código e validação

| Arquivo | Responsabilidade |
| --- | --- |
| [`main.py`](main.py) | Interface de linha de comando e apresentação dos resultados. |
| [`olist_agents.py`](olist_agents.py) | Perfis, prompts, roteamento, dependências e orquestração. |
| [`olist_analytics.py`](olist_analytics.py) | Indicadores determinísticos e qualidade dos dados. |
| [`test_olist_agents.py`](test_olist_agents.py) | Testes de seleção, contexto e fluxo multiagente. |
| [`test_olist_analytics.py`](test_olist_analytics.py) | Testes de indicadores, amostragem e cenários financeiros. |

Executar os testes:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_olist_agents test_olist_analytics
```

## 10. Próximas fases e entregáveis

1. Detalhar as jornadas de Voz do Cliente e Atendimento antes e depois do piloto.
2. Prototipar esses dois agentes em ferramenta no-code e validar uma amostra.
3. Conectar o fluxo Logística → Atendimento → Retenção.
4. Definir governança, métricas de escala e níveis de autonomia.

O código e esta documentação não substituem o relatório executivo diagramado de
10–20 páginas nem o vídeo de até cinco minutos; esses permanecem entregáveis de
comunicação separados.
