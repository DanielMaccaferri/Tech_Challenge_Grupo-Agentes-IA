# Guia do usuário iniciante — Olist Multiagente

## Para que serve?

Você escreve uma pergunta de negócio, fornece dados em um arquivo JSON e recebe um
briefing com indicadores, evidências, limitações e recomendações. Por exemplo:

> Quais pedidos entregues chegaram depois da data prevista e o que fazer a seguir?

O programa funciona pelo PowerShell; ainda não tem telas ou botões. Não é preciso
editar o código Python, mas é preciso ter uma pergunta, dados no formato aceito e
acesso à chave da API do modelo para executar uma análise com IA.

## O que cada etapa faz — e por quê

| Etapa | O que acontece | Por que existe |
| --- | --- | --- |
| 1. Consultar os agentes | Mostra especialistas, planejamento, relatórios e o agente opcional de design para Figma. | Você entende os papéis disponíveis antes de enviar um pedido. |
| 2. Preparar os dados | Lê tabelas JSON e valida se cada linha tem formato correto. | Evita descartar dados inválidos silenciosamente. |
| 3. Calcular indicadores | Mede atrasos, avaliações, recompra e qualidade dos dados localmente. | Cria uma linha de base verificável antes da interpretação do modelo. |
| 4. Planejar especialistas | O Copiloto Executivo escolhe os agentes relevantes. | Evita chamar todos os agentes para perguntas que não precisam deles. |
| 5. Fazer os repasses | Ativa pré-requisitos e passa apenas os dados necessários a cada especialista. | Mantém o efeito cascata e reduz exposição de dados. |
| 6. Gerar o briefing | O Agente de Relatórios reúne conclusões, fontes, riscos e lacunas. | Ajuda a diretoria a distinguir evidências de hipóteses. |
| 7. Revisar | Uma pessoa aprova qualquer ação ou comunicação externa. | O protótipo não envia mensagens nem altera pedidos. |

Essas razões também estão documentadas nos comentários e docstrings de
[`main.py`](main.py), [`olist_agents.py`](olist_agents.py) e
[`olist_analytics.py`](olist_analytics.py).

## Componentes usados no projeto

| Componente | Onde está | Para que serve |
| --- | --- | --- |
| Interface PowerShell | [`main.py`](main.py) | Recebe sua pergunta, caminho do JSON e formato de saída; não exige editar o código. |
| Contexto de dados Olist | Arquivo JSON fornecido pelo usuário | Contém as tabelas e os registros usados na análise. O programa não lê CSV diretamente. |
| Tabelas Olist | `customers`, `orders`, `order_items`, `payments`, `order_reviews`, `products`, `sellers`, `geolocation` | Fontes históricas opcionais; cada indicador só é calculado quando tem as tabelas e os campos de que precisa. |
| Perfilador de indicadores | [`olist_analytics.py`](olist_analytics.py) | Calcula atrasos, avaliações, recompra e qualidade dos dados sem pedir ao modelo para inventar métricas. |
| Catálogo e regras dos agentes | [`olist_agents.py`](olist_agents.py) | Define objetivos, prompts, dados permitidos, dependências e limites de cada papel. |
| Orquestrador | `OlistMultiAgent` em [`olist_agents.py`](olist_agents.py) | Planeja as etapas, ativa dependências, executa camadas paralelas e chama o agente de relatórios. |
| Agente de Relatórios Executivos | `AGENTE_RELATORIOS` em [`olist_agents.py`](olist_agents.py) | Recebe indicadores agregados e pareceres e gera o briefing estruturado. Não exporta Word de 10–20 páginas. |
| Agente de Design para Figma | `FigmaDesignAgent` em [`figma_agent.py`](figma_agent.py) | Gera proposta de telas, componentes, acessibilidade e prompt para aplicar manualmente no Figma; não usa a API do Figma. |
| Modelo de linguagem | LangChain `ChatOpenAI`, por meio da API configurada | Executa o planejamento, os pareceres especializados e a geração estruturada do briefing. O modelo padrão é `gpt-4o-mini`. |
| Contratos de resposta | Modelos Pydantic em [`olist_agents.py`](olist_agents.py) | Padronizam campos como evidência, risco, fonte e recomendação para facilitar revisão e leitura. |
| Execução paralela | `ThreadPoolExecutor` da biblioteca padrão do Python | Executa especialistas independentes da mesma camada ao mesmo tempo. |
| Testes | `unittest` e os arquivos [`test_olist_agents.py`](test_olist_agents.py) e [`test_olist_analytics.py`](test_olist_analytics.py) | Verificam seleção, repasses, proteções e cálculos sem chamar a API real. |
| Revisão humana | Pessoa responsável, fora do sistema | Confere recomendações e aprova qualquer comunicação ou ação externa. |

O fluxo Olist usa Python 3.10+ e módulos padrão como `argparse`, `json`, `datetime` e
`concurrent.futures`, além de LangChain (`langchain_core` e `langchain_openai`) e
Pydantic. O arquivo [`requirements.txt`](requirements.txt) também contém dependências
de outras demonstrações do repositório; busca web e ferramentas matemáticas não são
chamadas pelo fluxo principal Olist.

## Quem inicia e coordena cada etapa

Para uma versão em texto simples, fácil de consultar ou compartilhar, abra
[`AGENTES_POR_ETAPA.txt`](AGENTES_POR_ETAPA.txt).

| Etapa | Quem inicia ou coordena | O que acontece |
| --- | --- | --- |
| Pergunta e envio dos dados | Você | Informa a necessidade em linguagem simples e seleciona o JSON de contexto. |
| Validação da entrada | `main.py` | Confere pergunta, credencial e formato do arquivo antes de chamar o modelo. |
| Indicadores locais | `OlistMultiAgent` chama `calcular_indicadores` | Mede o que existe nas tabelas primeiro; campos ausentes permanecem “não disponíveis”. |
| Escolha dos especialistas | Copiloto Executivo / Supervisor | Analisa pergunta, indicadores agregados e mapa dos oito desafios, depois seleciona os papéis pertinentes. |
| Resolução de dependências | Orquestrador em código | Valida a seleção e monta as camadas. Essa regra determinística impede um handoff antes de seu pré-requisito. |
| Camada 1 | Voz do Cliente e/ou Logística Preditiva | Se selecionados, começam sem depender de outro especialista e podem rodar em paralelo. |
| Camada 2 | Orquestrador após receber os pareceres necessários | Atendimento espera Logística; Retenção e Copiloto do Vendedor esperam Voz do Cliente e Logística. |
| Geração do briefing | Agente de Relatórios Executivos | Sempre reúne indicadores agregados e pareceres dos especialistas; produz saída estruturada para terminal ou JSON. |
| Exibição e decisão | `main.py`, depois você ou a equipe | Mostra o briefing no terminal ou em JSON; uma pessoa revisa antes de qualquer ação externa. |

O Copiloto Executivo planeja, e o Agente de Relatórios produz a síntese final.
`OlistMultiAgent` é quem efetivamente ordena as chamadas; nenhum agente controla
diretamente outros sistemas, inicia campanhas, envia mensagens ou altera pedidos. Se
um especialista depender de outro, o orquestrador executa primeiro o pré-requisito e
passa seu parecer como contexto.

O Agente de Design para Figma é uma opção separada: ele não roda em análises de
pedidos; gera uma especificação visual e um prompt para copiar manualmente no Figma.

### Papel de cada agente na execução

| Agente | Quando participa | O que entrega |
| --- | --- | --- |
| Copiloto Executivo / Supervisor | Inicia o planejamento depois dos indicadores. | Escolhe os especialistas e justifica a seleção. |
| Agente de Relatórios Executivos | Depois dos especialistas selecionados e suas dependências. | Gera briefing com fontes, recomendações, riscos e lacunas; não cria documento Word de 10–20 páginas. |
| Agente de Design para Figma | Somente quando você usa `--figma`. | Produz uma proposta de interface e um prompt para aplicação manual; não acessa nem altera arquivos do Figma. |
| Voz do Cliente | Primeira camada, quando a pergunta envolve avaliações ou experiência. | Causas observadas nos reviews negativos amostrados; não extrapola a amostra para toda a base. |
| Logística Preditiva | Primeira camada, quando a pergunta envolve entregas, atrasos ou acompanhamento. | Alertas com pedido e evidência disponível; não atribui culpa sem dados. |
| Atendimento | Depois de Logística, quando o supervisor seleciona atendimento. | Minuta contextualizada; precisa de `order_id` e permanece sem envio. |
| Retenção | Depois de Voz do Cliente e Logística, quando selecionada. | Sinais de recompra e, se houver consentimento explícito, uma minuta de reengajamento. |
| Copiloto do Vendedor | Depois de Voz do Cliente e Logística, quando selecionado. | Sugestões de coaching; só compara um vendedor com ao menos 30 pedidos. |

## Fundamentação para o Tech Challenge

- **Cobrir oito desafios com cinco especialistas:** os desafios se sobrepõem. Reutilizar
  Voz do Cliente, Logística, Atendimento, Retenção e Copiloto do Vendedor evita criar
  um agente isolado para cada item e permite análises combinadas.
- **Demonstrar papéis distintos de agentes:** o Copiloto Executivo planeja, cinco
  especialistas analisam domínios diferentes e o Agente de Relatórios estrutura a
  síntese final. Há ainda um agente opcional de design para Figma. São oito papéis
  cadastrados; cinco são especialistas da análise Olist.
- **Medir antes de interpretar:** atrasos e outros indicadores são calculados por código
  a partir dos dados fornecidos. Isso facilita repetir a medição e evita apresentar
  uma estimativa do modelo como fato.
- **Usar dependências explícitas:** Atendimento pode aproveitar um alerta logístico;
  Retenção e Vendedor podem aproveitar avaliações e logística. O sequenciamento mantém
  a justificativa de cada handoff rastreável.
- **Limitar dados por função:** cada agente recebe apenas tabelas, identificadores e
  indicadores relevantes ao seu trabalho. Reviews negativos são amostrados; comparações
  individuais de vendedor exigem pelo menos 30 pedidos.
- **Manter supervisão humana:** mensagens de atendimento e reengajamento são minutas,
  e a análise não substitui decisões de negócio. Consentimento, qualidade da amostra e
  limites do histórico precisam ser conferidos por uma pessoa.
- **Não prometer o que os dados não medem:** o conjunto Olist é histórico; não contém
  custos internos nem contatos reais de atendimento. Relação entre atraso e nota é
  descritiva, não prova causalidade, e o business case é receita bruta baseada em
  premissas explícitas.

## Como o protótipo cobre os oito desafios

Além dos especialistas listados para cada desafio, o Copiloto Executivo sempre
planeja a análise e o Agente de Relatórios Executivos sempre gera o briefing.
O agente Figma é uma ferramenta visual opcional e não participa desses cálculos.

| Desafio do Tech Challenge | Agentes que contribuem |
| --- | --- |
| Experiência do cliente | Voz do Cliente, Atendimento e Logística Preditiva |
| Eficiência logística | Logística Preditiva e Copiloto do Vendedor |
| Retenção e fidelização | Retenção, Voz do Cliente e Logística Preditiva |
| Análise de avaliações | Voz do Cliente |
| Eficiência operacional | Copiloto do Vendedor, Atendimento e Logística Preditiva |
| Automação de processos | Atendimento, Logística Preditiva e Retenção |
| Apoio à tomada de decisão | Copiloto Executivo e especialistas relevantes |
| Escalabilidade operacional | Atendimento, Logística Preditiva, Retenção e Copiloto do Vendedor |

## Passo a passo no Windows

Abra o PowerShell e entre na pasta do projeto:

```powershell
Set-Location 'C:\Estudo_Python\react_demo'
```

### 1. Veja os agentes sem configurar a IA

Este comando não chama a API:

```powershell
.\.venv\Scripts\python.exe .\main.py --listar-agentes
```

### 2. Prepare um arquivo de dados

O programa aceita JSON, não lê CSV diretamente. Se seus dados estão em CSV, primeiro
é necessário convertê-los para JSON com a estrutura abaixo ou preparar a conversão
com uma ferramenta apropriada.

Abra o Bloco de Notas:

```powershell
notepad.exe .\dados.json
```

Cole o exemplo, salve e feche o arquivo. Os registros são fictícios e servem somente
para demonstrar o formato; não use os resultados desse pequeno exemplo como métricas
reais da Olist.

```json
{
  "orders": [
    {
      "order_id": "PEDIDO_EXEMPLO_001",
      "customer_id": "CLIENTE_EXEMPLO_001",
      "order_status": "delivered",
      "order_purchase_timestamp": "2018-01-01",
      "order_delivered_customer_date": "2018-01-10",
      "order_estimated_delivery_date": "2018-01-08"
    }
  ],
  "customers": [
    {
      "customer_id": "CLIENTE_EXEMPLO_001",
      "customer_unique_id": "CLIENTE_UNICO_EXEMPLO_001",
      "customer_state": "SP"
    }
  ],
  "order_reviews": [
    {
      "review_id": "AVALIACAO_EXEMPLO_001",
      "order_id": "PEDIDO_EXEMPLO_001",
      "review_score": 1,
      "review_comment_message": "Meu pedido chegou atrasado",
      "review_creation_date": "2018-01-12"
    }
  ],
  "order_items": [
    {
      "order_id": "PEDIDO_EXEMPLO_001",
      "seller_id": "VENDEDOR_EXEMPLO_001",
      "product_id": "PRODUTO_EXEMPLO_001"
    }
  ]
}
```

Para dados reais, mantenha os nomes das tabelas e campos esperados pelo dataset Olist.
Inclua somente registros relevantes à pergunta; identificadores como `order_id`,
`customer_unique_id` e `seller_id` ajudam a limitar cada análise ao alvo correto.

### 3. Configure a chave de acesso ao modelo

Solicite acesso ao responsável pelo ambiente e informe a chave somente no PowerShell:

```powershell
$env:OPENAI_API_KEY = "COLE_A_CHAVE_FORNECIDA_AQUI"
```

Essa configuração vale para a janela atual do PowerShell. Não cole a chave em
`dados.json`, no código, neste chat ou em arquivos que serão enviados ao GitHub.
Durante a análise, o contexto fornecido é enviado ao provedor do modelo; anonimize
identificadores e retire dados pessoais dos comentários antes de prosseguir.

### 4. Gere uma proposta visual para o Figma (opcional)

O agente usa a descrição e o catálogo de agentes do projeto para gerar telas,
componentes, interações, acessibilidade e um prompt que você pode copiar no Figma:

```powershell
.\.venv\Scripts\python.exe .\main.py `
  --figma "Crie um painel executivo para acompanhar os agentes Olist"
```

Para receber a especificação como JSON, acrescente `--json`. Esse comando usa a
variável `OPENAI_API_KEY`, mas não precisa de token do Figma: ele não acessa, cria
nem altera arquivos no Figma. Você aplica manualmente o prompt gerado.

### 5. Faça uma pergunta em linguagem simples

```powershell
.\.venv\Scripts\python.exe .\main.py `
  --pergunta "Quais pedidos entregues chegaram depois da data prevista?" `
  --contexto .\dados.json
```

Para obter a mesma resposta como JSON, acrescente `--json`:

```powershell
.\.venv\Scripts\python.exe .\main.py `
  --pergunta "Resuma os motivos das avaliações baixas." `
  --contexto .\dados.json `
  --json
```

Se não informar `--pergunta`, o programa perguntará o que você deseja analisar. Sem
`--contexto`, não haverá dados da Olist para calcular indicadores.

## Como entender a resposta

- **Plano:** quais agentes foram solicitados e quais pré-requisitos foram ativados.
- **Indicadores observados:** métricas calculadas com as tabelas recebidas.
- **Resumo executivo:** conclusão e recomendações para apoiar uma decisão.
- **Evidências e fontes:** os dados que sustentam cada parecer.
- **Dados pendentes/limitações:** o que não foi possível calcular com a entrada.
- **Minuta não enviada:** texto proposto para revisão; o programa não envia mensagens.

`null` ou “não disponível” quer dizer que faltam dados ou campos — não significa zero.
Uma associação entre atraso e nota baixa não prova que um causou o outro. A quantidade
de pedidos com sinais de problema é uma proxy, não a quantidade real de contatos ao
atendimento. Cenários financeiros só aparecem com premissas explícitas e representam
receita bruta, não lucro ou ROI.

## Como rodar os testes do Olist

Na pasta do projeto, execute:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_olist_agents test_olist_analytics
```

Esse comando testa o orquestrador e os indicadores sem chamar a API. Embora
`python -m unittest -v` também funcione, o comando acima seleciona somente os testes
do Olist e evita executar demonstrações de outros agentes.

## Dúvidas comuns

| Mensagem ou situação | O que verificar |
| --- | --- |
| `Configure a variável de ambiente OPENAI_API_KEY` | Defina a chave na janela atual do PowerShell e tente novamente. |
| Arquivo de contexto não encontrado | Confirme que `dados.json` está na pasta do projeto ou use o caminho completo. |
| Erro dizendo que tabela deve conter objetos JSON | Cada tabela deve ser uma lista com registros entre `{}`; verifique vírgulas e aspas. |
| Análise individual sem alvo | Informe o `order_id`, `customer_unique_id`, `seller_id` ou pedidos em trânsito, conforme a pergunta. |
| Contexto excede o limite | Remova linhas e campos que não ajudam a responder; evite enviar a base inteira. |
| Comparação de vendedor não disponível | O programa exige pelo menos 30 pedidos para comparar um vendedor individualmente. |

## Se o ambiente ainda não estiver instalado

Use Python 3.10 ou superior. A partir da pasta do projeto, crie o ambiente e instale
as dependências uma única vez:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Depois, volte ao passo 1. Se a pasta `.venv` já existir e os comandos funcionarem,
não é necessário recriá-la.
