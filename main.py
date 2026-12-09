"""Interface para análise multiagente da Olist e especificações visuais para Figma.

O caminho é: escolher uma pergunta, ler o contexto JSON, executar os agentes e
mostrar o briefing; ou pedir uma proposta de design para aplicar manualmente no
Figma. A listagem de agentes funciona sem configurar a API do modelo.
"""

import argparse
import json
import os
from pathlib import Path
from typing import Any, Sequence

from langchain_openai import ChatOpenAI

from figma_agent import EspecificacaoFigma, FigmaDesignAgent
from olist_agents import (
    AGENTES,
    MAPA_DESAFIOS,
    OlistMultiAgent,
    ResultadoExecucao,
)


def _carregar_contexto(caminho: Path | None) -> dict[str, Any]:
    """Lê o arquivo de dados do usuário sem esconder erros de formato ou leitura."""
    # O contrato de entrada aceita apenas JSON tabular; falhas de leitura ou
    # registros inválidos são exibidos ao usuário, nunca convertidos em sucesso.
    if caminho is None:
        return {}

    with caminho.open("r", encoding="utf-8") as arquivo:
        contexto = json.load(arquivo)

    if not isinstance(contexto, dict):
        raise ValueError("O arquivo de contexto deve conter um objeto JSON.")
    return contexto


def _imprimir_agentes() -> None:
    """Apresenta os papéis em linguagem de negócio antes de pedir uma análise."""
    # O usuário pode escolher a pergunta sabendo o que cada agente faz, quais
    # indicadores acompanha e quais ações continuam sob aprovação humana.
    for agente in AGENTES.values():
        print(f"{agente.nome} ({agente.id})")
        print(f"  Objetivo: {agente.objetivo}")
        print(f"  Problema: {agente.problema}")
        print(f"  Usuários: {', '.join(agente.usuarios)}")
        print(f"  Benefício: {agente.beneficio}")
        print(f"  KPI: {agente.kpi}")
        print(f"  Meta 12 meses: {agente.meta_12_meses}")
        print(f"  Autonomia: {agente.autonomia}")
        print(f"  Risco / mitigação: {agente.risco} / {agente.mitigacao}")

    print("\nCobertura dos oito desafios:")
    for desafio, agente_ids in MAPA_DESAFIOS.items():
        nomes = ", ".join(AGENTES[agente_id].nome for agente_id in agente_ids)
        print(f"  {desafio}: {nomes}")


def _imprimir_resultado(resultado: ResultadoExecucao) -> None:
    """Mostra primeiro o contexto e os dados, depois as conclusões e recomendações."""
    # O relatório começa pelo plano e pelas linhas de base, antes dos pareceres.
    plano = resultado.plano
    resposta = resultado.resposta

    print("\nPLANO")
    print(plano.justificativa)
    print(f"Solicitados: {', '.join(plano.agentes_solicitados)}")
    print(f"Executados: {', '.join(plano.agentes_executados)}")
    if plano.dependencias_ativadas:
        print(f"Dependências ativadas: {', '.join(plano.dependencias_ativadas)}")

    print("\nINDICADORES OBSERVADOS")
    for chave in (
        "logistica",
        "reviews",
        "retencao",
        "automacao",
        "vendedores",
        "escala",
        "qualidade_dos_dados",
        "business_case_recompra",
    ):
        print(f"- {chave}: {json.dumps(resultado.indicadores[chave], ensure_ascii=False)}")

    # O briefing exibe manchetes, fontes e decisões apenas quando há evidência.
    print("\nRESUMO EXECUTIVO")
    print(resposta.resumo_executivo)
    if resposta.manchetes:
        print("\nMANCHETES")
        for manchete in resposta.manchetes:
            print(f"- {manchete.titulo} | fonte: {manchete.fonte}")
            if manchete.indicador or manchete.valor_observado or manchete.variacao:
                print(
                    f"  {manchete.indicador or 'Indicador'}: "
                    f"{manchete.valor_observado or 'não disponível'} "
                    f"({manchete.variacao or 'variação não disponível'})"
                )

    for titulo, chave in (
        ("O QUE PIOROU", resposta.o_que_piorou),
        ("RECOMENDAÇÕES", resposta.recomendacoes),
        ("RISCOS E LIMITAÇÕES", resposta.riscos_e_limitacoes),
        ("DADOS PENDENTES", resposta.dados_pendentes),
    ):
        if chave:
            print(f"\n{titulo}")
            for item in chave:
                print(f"- {item}")
    if resposta.decisao_requerida:
        print(f"\nDECISÃO: {resposta.decisao_requerida}")
        for opcao in resposta.opcoes_decisao:
            print(f"- {opcao.opcao}")
            print(f"  Prós: {', '.join(opcao.pros) or 'não informado'}")
            print(f"  Contras: {', '.join(opcao.contras) or 'não informado'}")

    # Cada parecer preserva origem, confiança, handoffs e a indicação de amostra.
    print("\nANÁLISES DOS AGENTES")
    for agente_id, parecer in resultado.pareceres.items():
        print(f"\n{AGENTES[agente_id].nome}: {parecer.conclusao}")
        print(f"  Confiança: {parecer.confianca}")
        for evidencia in parecer.evidencias:
            print(f"  Evidência: {evidencia}")
        for recomendacao in parecer.recomendacoes:
            print(f"  Recomendação: {recomendacao}")
        if parecer.amostragem_reviews:
            print(
                "  Amostra de reviews: "
                f"{parecer.amostragem_reviews['enviadas_ao_agente']} de "
                f"{parecer.amostragem_reviews['elegiveis']}; validação manual de "
                f"{parecer.amostragem_reviews['validacao_manual_necessaria']} casos."
            )
        if parecer.resposta_cliente:
            print(f"  Minuta (não enviada): {parecer.resposta_cliente}")
        if parecer.mensagem_reengajamento:
            print(f"  Mensagem (não enviada): {parecer.mensagem_reengajamento}")
        if parecer.boletim_vendedor:
            print(f"  Boletim (não enviado): {parecer.boletim_vendedor}")


def _imprimir_especificacao_figma(especificacao: EspecificacaoFigma) -> None:
    """Exibe a proposta visual e o prompt que a pessoa copiará para o Figma."""
    print("ESPECIFICAÇÃO PARA PROTÓTIPO NO FIGMA")
    print(f"\nObjetivo: {especificacao.objetivo}")
    print(f"Público-alvo: {', '.join(especificacao.publico_alvo)}")

    for tela in especificacao.telas:
        print(f"\nTELA: {tela.nome}")
        print(f"Objetivo: {tela.objetivo}")
        print(f"Componentes: {', '.join(tela.componentes)}")
        if tela.interacoes:
            print(f"Interações: {', '.join(tela.interacoes)}")

    for titulo, itens in (
        ("FLUXO PRINCIPAL", especificacao.fluxo_principal),
        ("COMPONENTES COMPARTILHADOS", especificacao.componentes_compartilhados),
        ("DIRETRIZES VISUAIS", especificacao.diretrizes_visuais),
        ("ACESSIBILIDADE", especificacao.acessibilidade),
        ("LIMITAÇÕES", especificacao.limitacoes),
    ):
        if itens:
            print(f"\n{titulo}")
            for item in itens:
                print(f"- {item}")

    print("\nPROMPT PARA COPIAR NO FIGMA")
    print(especificacao.prompt_para_figma)


def main(argv: Sequence[str] | None = None) -> int:
    """Recebe as opções do usuário e coordena a execução, sem alterar dados Olist."""
    # CLI separa descoberta de papéis da execução que exige modelo e credencial.
    parser = argparse.ArgumentParser(
        description="Orquestrador multiagente para o caso Olist."
    )
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument(
        "--pergunta",
        help="Pergunta em linguagem simples, por exemplo: quais pedidos atrasaram?",
    )
    modo.add_argument(
        "--figma",
        metavar="PEDIDO",
        help=(
            "Gera uma especificação de telas e um prompt para uso manual no Figma; "
            "não acessa a API do Figma."
        ),
    )
    parser.add_argument(
        "--contexto",
        type=Path,
        help="Arquivo JSON com dados das tabelas Olist (opcional, mas recomendado).",
    )
    parser.add_argument(
        "--modelo",
        default="gpt-4o-mini",
        help="Modelo compatível com a API OpenAI (padrão: gpt-4o-mini).",
    )
    modo.add_argument(
        "--listar-agentes",
        action="store_true",
        help="Exibe os agentes disponíveis sem chamar a API.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime plano, pareceres e síntese em JSON para auditoria ou integração.",
    )
    args = parser.parse_args(argv)

    if args.listar_agentes:
        # Este caminho não cria cliente de IA: qualquer pessoa pode consultar
        # os papéis e a cobertura do desafio sem configurar uma chave.
        _imprimir_agentes()
        return 0

    if args.figma is not None:
        if args.contexto is not None:
            parser.error("--contexto não é usado com --figma.")
        if not args.figma.strip():
            parser.error("Descreva a interface desejada após --figma.")
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("Configure a variável de ambiente OPENAI_API_KEY.")

        agente_figma = FigmaDesignAgent(
            ChatOpenAI(model=args.modelo, temperature=0)
        )
        especificacao = agente_figma.gerar_especificacao(args.figma)
        if args.json:
            print(
                json.dumps(
                    especificacao.model_dump(),
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            _imprimir_especificacao_figma(especificacao)
        return 0

    # Falhar cedo explica o próximo passo ao usuário e evita uma chamada de API
    # quando a pergunta está vazia ou a credencial ainda não foi configurada.
    pergunta = args.pergunta or input("Qual problema da Olist deseja analisar? ").strip()
    if not pergunta:
        parser.error("Informe uma pergunta não vazia com --pergunta.")
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Configure a variável de ambiente OPENAI_API_KEY.")

    # O contexto é carregado uma vez. O orquestrador calcula indicadores e separa
    # os dados permitidos antes de cada especialista para evitar envios desnecessários.
    contexto = _carregar_contexto(args.contexto)
    orquestrador = OlistMultiAgent(
        ChatOpenAI(model=args.modelo, temperature=0)
    )
    resultado = orquestrador.analisar(pergunta, contexto)

    # O briefing padrão é mais legível para pessoas; JSON fica disponível para
    # auditoria, automações futuras ou análise por outra ferramenta.
    if args.json:
        print(json.dumps(resultado.model_dump(), ensure_ascii=False, indent=2))
    else:
        _imprimir_resultado(resultado)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
