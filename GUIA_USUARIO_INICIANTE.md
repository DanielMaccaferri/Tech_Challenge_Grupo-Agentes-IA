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
| 1. Consultar os agentes | Mostra quem analisa avaliações, logística, atendimento, retenção e vendedores. | Você entende a cobertura do desafio antes de enviar uma pergunta. |
| 2. Preparar os dados | Lê tabelas JSON e valida se cada linha tem formato correto. | Evita descartar dados inválidos silenciosamente. |
| 3. Calcular indicadores | Mede atrasos, avaliações, recompra e qualidade dos dados localmente. | Cria uma linha de base verificável antes da interpretação do modelo. |
| 4. Planejar especialistas | O Copiloto Executivo escolhe os agentes relevantes. | Evita chamar todos os agentes para perguntas que não precisam deles. |
| 5. Fazer os repasses | Ativa pré-requisitos e passa apenas os dados necessários a cada especialista. | Mantém o efeito cascata e reduz exposição de dados. |
| 6. Montar o briefing | Reúne conclusões, fontes, riscos e lacunas. | Ajuda a diretoria a distinguir evidências de hipóteses. |
| 7. Revisar | Uma pessoa aprova qualquer ação ou comunicação externa. | O protótipo não envia mensagens nem altera pedidos. |

Essas razões também estão documentadas nos comentários e docstrings de
[`main.py`](main.py), [`olist_agents.py`](olist_agents.py) e
[`olist_analytics.py`](olist_analytics.py).

## Como o protótipo cobre os oito desafios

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

### 4. Faça uma pergunta em linguagem simples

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
