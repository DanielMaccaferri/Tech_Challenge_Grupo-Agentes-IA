"""Agente que prepara especificações visuais para aplicação manual no Figma."""

import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from olist_agents import AGENTE_FIGMA, AGENTES, MAPA_DESAFIOS


class TelaFigma(BaseModel):
    """Definição de uma tela com conteúdo e interações principais."""

    nome: str
    objetivo: str
    componentes: list[str] = Field(min_length=1)
    interacoes: list[str] = Field(default_factory=list)


class EspecificacaoFigma(BaseModel):
    """Contrato de saída pronto para orientar a criação de um protótipo."""

    objetivo: str
    publico_alvo: list[str] = Field(min_length=1)
    telas: list[TelaFigma] = Field(min_length=1)
    fluxo_principal: list[str] = Field(min_length=1)
    componentes_compartilhados: list[str] = Field(default_factory=list)
    diretrizes_visuais: list[str] = Field(min_length=1)
    acessibilidade: list[str] = Field(min_length=1)
    prompt_para_figma: str
    limitacoes: list[str] = Field(default_factory=list)


class FigmaDesignAgent:
    """Converte um pedido de interface em especificação, sem conectar ao Figma."""

    def __init__(self, modelo: ChatOpenAI) -> None:
        self.modelo = modelo

    def gerar_especificacao(self, pedido: str) -> EspecificacaoFigma:
        """Gera telas e um prompt copiável com base no portfólio atual do projeto."""
        pedido = pedido.strip()
        if not pedido:
            raise ValueError("Descreva a interface que deseja prototipar no Figma.")

        contexto_projeto = {
            "agentes": [
                {
                    "id": agente.id,
                    "nome": agente.nome,
                    "objetivo": agente.objetivo,
                }
                for agente in AGENTES.values()
            ],
            "desafios_cobertos": list(MAPA_DESAFIOS),
            "limites_conhecidos": [
                "A aplicação Olist atual é uma interface de linha de comando no PowerShell.",
                "O fluxo de análise apresenta um briefing no terminal ou em JSON.",
                "O projeto não possui interface web nem integração com a API do Figma.",
                "Minutas e recomendações precisam de revisão humana.",
            ],
        }
        instrucao = (
            f"PAPEL: {AGENTE_FIGMA.nome}.\n"
            f"OBJETIVO: {AGENTE_FIGMA.objetivo}\n"
            f"INSTRUÇÃO: {AGENTE_FIGMA.prompt}\n"
            "REGRAS: responda em português do Brasil. Use o catálogo do projeto e "
            "o pedido como fonte; não invente métricas, funcionalidades ou integrações. "
            "Apresente telas como proposta de protótipo, não como funcionalidades já "
            "implementadas. O prompt final deve ser claro, copiável e utilizável "
            "manualmente no Figma. Não solicite nem exponha tokens ou credenciais."
        )
        return self.modelo.with_structured_output(EspecificacaoFigma).invoke(
            [
                SystemMessage(
                    content=(
                        f"{instrucao}\nContexto do projeto: "
                        f"{json.dumps(contexto_projeto, ensure_ascii=False)}"
                    )
                ),
                HumanMessage(content=f"Pedido de design: {pedido}"),
            ]
        )
