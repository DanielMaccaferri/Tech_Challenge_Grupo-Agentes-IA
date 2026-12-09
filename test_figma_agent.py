import unittest
from unittest.mock import patch

from langchain_openai import ChatOpenAI

from figma_agent import EspecificacaoFigma, FigmaDesignAgent, TelaFigma


class FigmaDesignAgentTests(unittest.TestCase):
    def test_generates_manual_figma_spec_from_project_context(self) -> None:
        brief = "Crie um painel executivo para acompanhar pedidos e agentes."
        specification = EspecificacaoFigma(
            objetivo="Acompanhar indicadores e recomendações.",
            publico_alvo=["Gestores de operações"],
            telas=[
                TelaFigma(
                    nome="Visão geral",
                    objetivo="Resumir a operação.",
                    componentes=["Cartões de KPI", "Lista de alertas"],
                )
            ],
            fluxo_principal=["Abrir a visão geral", "Revisar um alerta"],
            diretrizes_visuais=["Usar contraste claro e hierarquia visual."],
            acessibilidade=["Não depender apenas de cores para representar status."],
            prompt_para_figma="Desenhe um painel responsivo com cartões e alertas.",
        )
        model = ChatOpenAI(model="gpt-4o-mini", api_key="sk-test")
        with patch.object(ChatOpenAI, "with_structured_output") as structured_output:
            structured_output.return_value.invoke.return_value = specification
            result = FigmaDesignAgent(model).gerar_especificacao(brief)

        self.assertEqual(result, specification)
        structured_output.assert_called_once_with(EspecificacaoFigma)
        messages = structured_output.return_value.invoke.call_args.args[0]
        self.assertIn(brief, str(messages[1].content))
        self.assertIn("não possui interface web", str(messages[0].content))
        self.assertIn("manualmente no Figma", str(messages[0].content))

    def test_rejects_empty_design_request_without_calling_model(self) -> None:
        model = ChatOpenAI(model="gpt-4o-mini", api_key="sk-test")
        with patch.object(ChatOpenAI, "with_structured_output") as structured_output:
            with self.assertRaisesRegex(ValueError, "Descreva a interface"):
                FigmaDesignAgent(model).gerar_especificacao("  ")

        structured_output.assert_not_called()

    def test_cli_figma_option_routes_the_design_request_to_the_agent(self) -> None:
        from main import main

        brief = "Crie um dashboard para acompanhamento de atrasos."
        specification = EspecificacaoFigma(
            objetivo="Acompanhar atrasos.",
            publico_alvo=["Operações"],
            telas=[
                TelaFigma(
                    nome="Visão geral",
                    objetivo="Exibir pedidos em risco.",
                    componentes=["Cartões de KPI"],
                )
            ],
            fluxo_principal=["Revisar pedidos em risco"],
            diretrizes_visuais=["Usar hierarquia visual clara."],
            acessibilidade=["Manter contraste adequado."],
            prompt_para_figma="Desenhe um painel de logística.",
        )
        with (
            patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}),
            patch("main.ChatOpenAI"),
            patch("main.FigmaDesignAgent") as agent_class,
            patch("main._imprimir_especificacao_figma") as print_specification,
        ):
            agent_class.return_value.gerar_especificacao.return_value = specification
            result = main(["--figma", brief])

        self.assertEqual(result, 0)
        agent_class.return_value.gerar_especificacao.assert_called_once_with(brief)
        print_specification.assert_called_once_with(specification)


if __name__ == "__main__":
    unittest.main()
