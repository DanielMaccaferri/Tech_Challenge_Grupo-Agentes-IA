# Mapa de agentes Olist — Mermaid

Diagrama conceitual do protótipo multiagente. As dependências indicam a ordem
necessária para os handoffs; os agentes da mesma camada podem executar em paralelo.
O supervisor seleciona os especialistas conforme a pergunta, então nem todos são
executados em toda análise.

```mermaid
flowchart TD
    U["Usuário<br/>pergunta + contexto JSON"] --> V["Validar formato e registros"]
    D[("Tabelas Olist fornecidas<br/>orders · customers · order_reviews<br/>order_items · payments · products<br/>sellers · geolocation")] --> V
    V --> P["Perfil local<br/>KPIs + qualidade dos dados"]
    P --> PL["Copiloto Executivo<br/>planeja e seleciona especialistas"]
    PL --> F["Filtrar contexto<br/>por papel, alvo e escopo"]

    subgraph C1["Camada 1 — análise independente"]
        VC["Voz do Cliente"]
        LP["Logística Preditiva"]
    end

    subgraph C2["Camada 2 — após os handoffs necessários"]
        AT["Atendimento"]
        RT["Retenção"]
        CV["Copiloto do Vendedor"]
    end

    F -->|"se selecionado"| VC
    F -->|"se selecionado"| LP
    F -->|"se selecionado"| AT
    F -->|"se selecionado"| RT
    F -->|"se selecionado"| CV

    LP -.->|dependência| AT
    VC -.->|dependência| RT
    LP -.->|dependência| RT
    VC -.->|dependência| CV
    LP -.->|dependência| CV

    VC --> R["Agente de Relatórios Executivos<br/>sintetiza evidências e lacunas"]
    LP --> R
    AT --> R
    RT --> R
    CV --> R
    P --> R

    R --> O["Briefing estruturado<br/>terminal ou JSON"]
    O --> H["Revisão humana<br/>antes de qualquer ação externa"]
    U --> FD["Agente de Design para Figma<br/>opcional via --figma"]
    FD --> FS["Especificação + prompt<br/>aplicados manualmente no Figma"]

    G["Governança<br/>dados mínimos · amostragem<br/>consentimento · limites de autonomia"] -.-> V
    G -.-> F
    G -.-> R
    G -.-> H
```

## Regras representadas

- Voz do Cliente e Logística Preditiva podem iniciar em paralelo.
- Atendimento depende do parecer de Logística Preditiva.
- Retenção e Copiloto do Vendedor dependem dos pareceres de Voz do Cliente e
  Logística Preditiva.
- O contexto é filtrado antes de cada especialista; os handoffs contêm pareceres
  relevantes, não a base completa.
- O Copiloto Executivo planeja a seleção; o Agente de Relatórios recebe os resultados
  e gera o briefing final em toda análise.
- O Agente de Design para Figma é um fluxo opcional, separado da análise de pedidos;
  gera uma especificação e não acessa a API nem altera um arquivo Figma.
- A saída é um briefing ou JSON. O protótipo não envia mensagens nem altera dados
  da Olist; minutas e recomendações permanecem sujeitas à revisão humana. A exportação
  para Word de 10–20 páginas ainda não está implementada.

Os perfis, prompts e dependências estão definidos em
[`olist_agents.py`](olist_agents.py); o fluxo geral e os limites estão documentados
em [`README.md`](README.md).
