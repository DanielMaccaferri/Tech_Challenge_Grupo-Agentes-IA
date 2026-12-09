import json
import unittest
from threading import Lock
from unittest.mock import patch

from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from olist_agents import (
    AGENTES,
    AGENTES_ESPECIALISTAS,
    MAPA_DESAFIOS,
    AlertaAtraso,
    ParecerAgente,
    PlanoDoSupervisor,
    RespostaExecutiva,
    OlistMultiAgent,
    contexto_do_agente,
    organizar_camadas,
    selecionar_agentes,
)


class OlistAgentsTests(unittest.TestCase):
    def test_portfolio_covers_eight_challenges_and_includes_report_agent(self) -> None:
        self.assertEqual(len(AGENTES_ESPECIALISTAS), 5)
        self.assertIn("copiloto_executivo", AGENTES)
        self.assertIn("agente_relatorios", AGENTES)
        self.assertIn("agente_figma", AGENTES)
        self.assertEqual(len(AGENTES), 8)
        self.assertEqual(len(MAPA_DESAFIOS), 8)
        for especialistas in MAPA_DESAFIOS.values():
            self.assertTrue(especialistas)
            self.assertTrue(set(especialistas) <= set(AGENTES_ESPECIALISTAS))

        for agente in AGENTES.values():
            self.assertTrue(agente.objetivo)
            self.assertTrue(agente.problema)
            self.assertTrue(agente.usuarios)
            self.assertTrue(agente.beneficio)
            self.assertTrue(agente.kpi)
            self.assertTrue(agente.meta_12_meses)
            self.assertTrue(agente.risco)
            self.assertTrue(agente.mitigacao)
            self.assertTrue(agente.prompt)

    def test_selection_rejects_empty_or_unknown_agents_and_removes_duplicates(self) -> None:
        self.assertEqual(
            selecionar_agentes(["voz_cliente", "voz_cliente", "atendimento"]),
            ["voz_cliente", "atendimento"],
        )
        with self.assertRaisesRegex(ValueError, "nenhum especialista"):
            selecionar_agentes([])
        with self.assertRaisesRegex(ValueError, "desconhecido"):
            selecionar_agentes(["financeiro"])

    def test_dependencies_create_ordered_cascade_layers(self) -> None:
        self.assertEqual(
            organizar_camadas(["copiloto_vendedor"]),
            [["voz_cliente", "logistica"], ["copiloto_vendedor"]],
        )
        self.assertEqual(
            organizar_camadas(["atendimento"]),
            [["logistica"], ["atendimento"]],
        )

    def test_agent_context_is_scoped_and_contains_dependency_handoff(self) -> None:
        parecer_logistica = ParecerAgente(
            conclusao="O pedido está atrasado segundo as datas recebidas.",
            confianca="alta",
        )
        contexto = contexto_do_agente(
            {
                "orders": [{"order_id": "pedido-1"}],
                "payments": [{"payment_value": 20}],
                "geolocation": [{"geolocation_state": "SP"}],
                "order_id": "pedido-1",
                "mensagem_cliente": "Onde está meu pedido?",
            },
            "atendimento",
            pareceres={"logistica": parecer_logistica},
        )

        self.assertEqual(
            set(contexto["tabelas"]),
            {"orders", "payments"},
        )
        self.assertNotIn("geolocation", contexto["tabelas"])
        self.assertEqual(
            contexto["contexto_adicional"],
            {
                "mensagem_cliente": "Onde está meu pedido?",
                "order_id": "pedido-1",
            },
        )
        self.assertEqual(
            contexto["saidas_das_dependencias"]["logistica"]["conclusao"],
            parecer_logistica.conclusao,
        )

    def test_reviews_agent_receives_reproducible_negative_comment_sample(self) -> None:
        reviews = [
            {
                "order_id": f"pedido-{index}",
                "review_score": 1 if index % 2 else 5,
                "review_comment_message": f"comentário {index}",
            }
            for index in range(300)
        ]
        base = {"order_reviews": reviews}

        first = contexto_do_agente(base, "voz_cliente")
        second = contexto_do_agente(base, "voz_cliente")
        amostra = first["amostragem_reviews"]

        self.assertEqual(first["tabelas"], second["tabelas"])
        self.assertEqual(amostra["elegiveis"], 150)
        self.assertEqual(amostra["enviadas_ao_agente"], 150)
        self.assertEqual(amostra["validacao_manual_necessaria"], 30)
        self.assertTrue(
            all(review["review_score"] == 1 for review in first["tabelas"]["order_reviews"])
        )

    def test_orchestrator_executes_cascade_and_synthesizes_cited_findings(self) -> None:
        dados_recebidos: dict[str, dict[str, object]] = {}
        chamadas_relatorio: list[tuple[str, str]] = []
        lock = Lock()

        def fake_structured_output(schema: type[BaseModel]) -> object:
            class FakeRunnable:
                def invoke(self, messages: list[BaseMessage]) -> object:
                    if schema is PlanoDoSupervisor:
                        return PlanoDoSupervisor(
                            agentes=["atendimento", "retencao"],
                            justificativa="A pergunta exige atendimento e recuperação.",
                        )
                    if schema is ParecerAgente:
                        prompt = str(messages[0].content)
                        agente_id = next(
                            agente_id
                            for agente_id, agente in AGENTES_ESPECIALISTAS.items()
                            if f"PAPEL: {agente.nome}." in prompt
                        )
                        payload = str(messages[1].content).split(
                            "Contexto autorizado: ", maxsplit=1
                        )[1]
                        with lock:
                            dados_recebidos[agente_id] = json.loads(payload)
                        return ParecerAgente(
                            conclusao=f"Conclusão de {agente_id}.",
                            confianca="media",
                            alertas_logisticos=(
                                [
                                    AlertaAtraso(
                                        order_id="pedido-1",
                                        risco="alto",
                                        evidencia="Data entregue posterior à estimada.",
                                        acao_recomendada="Sugerir acompanhamento.",
                                    )
                                ]
                                if agente_id == "logistica"
                                else []
                            ),
                            mensagem_reengajamento=(
                                "Mensagem de retenção que aguarda aprovação."
                                if agente_id == "retencao"
                                else None
                            ),
                        )
                    if schema is RespostaExecutiva:
                        chamadas_relatorio.append(
                            (str(messages[0].content), str(messages[1].content))
                        )
                        return RespostaExecutiva(
                            resumo_executivo="Atrasos devem ser analisados antes do contato.",
                        )
                    raise AssertionError(f"Esquema inesperado: {schema}")

            return FakeRunnable()

        modelo = ChatOpenAI(model="gpt-4o-mini", api_key="sk-test")
        with patch.object(
            ChatOpenAI,
            "with_structured_output",
            side_effect=fake_structured_output,
        ):
            resultado = OlistMultiAgent(modelo).analisar(
                "Investigue o atraso e recomende recuperação.",
                {
                    "orders": [
                        {
                            "order_id": "pedido-1",
                            "order_status": "delivered",
                            "order_delivered_customer_date": "2018-01-10",
                            "order_estimated_delivery_date": "2018-01-08",
                        }
                    ],
                    "order_reviews": [
                        {
                            "order_id": "pedido-1",
                            "review_score": 1,
                            "review_comment_message": "Atrasou.",
                        }
                    ],
                    "customers": [
                        {"customer_id": "c1", "customer_unique_id": "u1"}
                    ],
                    "order_id": "pedido-1",
                    "customer_unique_id": "u1",
                },
            )

        self.assertEqual(
            resultado.plano.agentes_executados,
            [
                "copiloto_executivo",
                "voz_cliente",
                "logistica",
                "atendimento",
                "retencao",
                "agente_relatorios",
            ],
        )
        self.assertEqual(len(chamadas_relatorio), 1)
        self.assertIn(
            "PAPEL: Agente de Relatórios Executivos.",
            chamadas_relatorio[0][0],
        )
        self.assertIn("Pareceres com origem", chamadas_relatorio[0][1])
        self.assertIn(
            "logistica",
            dados_recebidos["atendimento"]["saidas_das_dependencias"],
        )
        self.assertEqual(
            set(dados_recebidos["retencao"]["saidas_das_dependencias"]),
            {"voz_cliente", "logistica"},
        )
        self.assertEqual(
            resultado.resposta.resumo_executivo,
            "Atrasos devem ser analisados antes do contato.",
        )
        self.assertIsNone(resultado.pareceres["retencao"].mensagem_reengajamento)
        self.assertTrue(resultado.pareceres["atendimento"].requer_revisao_humana)


if __name__ == "__main__":
    unittest.main()
