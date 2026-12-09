"""Demonstração manual do agente ReAct legado, separada dos testes do Olist.

O nome ``test.py`` faz com que o unittest importe este módulo durante a descoberta.
Por isso, a chamada externa só pode acontecer quando a pessoa executar o arquivo
diretamente, nunca apenas por ele ser importado como parte de uma suíte de testes.
"""


def main() -> None:
    """Cria e executa a demonstração somente quando solicitada explicitamente."""
    from langchain_community.agent_toolkits.load_tools import load_tools
    from langchain_classic.agents import AgentType, initialize_agent
    from langchain_openai import OpenAI

    llm = OpenAI(temperature=0)
    # As ferramentas representam a busca de cotação e o cálculo solicitado no demo.
    tools = load_tools(["serpapi", "llm-math"], llm=llm)
    agent = initialize_agent(
        tools,
        llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
    )
    agent.run("Pesquise a cotação atual da NVIDIA e calcule o valor de 10 cotas.")


if __name__ == "__main__":
    main()
