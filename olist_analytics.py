"""Indicadores locais para o Tech Challenge, calculados sem pedir ao modelo.

Esta separação dá uma linha de base reproduzível antes da interpretação dos agentes:
se a tabela ou o campo não foi informado, o resultado fica indisponível em vez de
parecer um zero real.
"""

from collections import defaultdict
from datetime import datetime, timezone
from math import isfinite
from random import Random
from typing import TypeGuard


Record = dict[str, object]

# Estas oito tabelas são as fontes do caso; a ausência de uma fonte é reportada
# explicitamente para a diretoria não confundir falta de dado com bom resultado.
TABELAS_OLIST = (
    "customers",
    "orders",
    "order_items",
    "payments",
    "order_reviews",
    "products",
    "sellers",
    "geolocation",
)


def _is_record(value: object) -> TypeGuard[Record]:
    """Reconhece objetos JSON com nomes de campo textuais."""
    return isinstance(value, dict) and all(isinstance(key, str) for key in value)


def _registros(contexto: dict[str, object], tabela: str) -> list[Record] | None:
    """Normaliza uma tabela JSON e rejeita linhas inválidas em vez de descartá-las."""
    if tabela not in contexto:
        return None

    valor = contexto[tabela]
    if valor is None:
        return []
    if _is_record(valor):
        return [valor]
    if not isinstance(valor, list):
        raise ValueError(f"A tabela '{tabela}' deve ser uma lista ou um objeto JSON.")

    linhas_invalidas = [
        indice for indice, linha in enumerate(valor) if not _is_record(linha)
    ]
    if linhas_invalidas:
        raise ValueError(
            f"A tabela '{tabela}' contém linhas que não são objetos JSON: "
            f"{linhas_invalidas[:5]}."
        )
    return valor


def _data_hora(valor: object) -> datetime | None:
    """Converte datas ISO para UTC; valores ausentes ou inválidos não viram datas."""
    if isinstance(valor, datetime):
        data = valor
    elif isinstance(valor, str) and valor.strip():
        try:
            data = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None

    if data.tzinfo is None:
        return data.replace(tzinfo=timezone.utc)
    return data.astimezone(timezone.utc)


def _numero(valor: object) -> float | None:
    """Lê números comuns de JSON/planilha e rejeita valores que distorceriam KPIs."""
    if isinstance(valor, bool) or valor is None:
        return None
    try:
        numero = float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return numero if isfinite(numero) else None


def _id(valor: object) -> str | None:
    """Aceita somente identificadores textuais ou inteiros, sem valores vazios."""
    if not isinstance(valor, (str, int)) or isinstance(valor, bool):
        return None
    texto = str(valor).strip()
    return texto or None


def _revisoes_mais_recentes(
    revisoes: list[Record],
) -> tuple[list[Record], int, int]:
    """Mantém um review por pedido, preferindo a data de criação mais recente."""
    por_pedido: dict[str, tuple[datetime | None, int, Record]] = {}
    sem_pedido: list[Record] = []
    duplicadas = 0

    for indice, revisao in enumerate(revisoes):
        pedido_id = _id(revisao.get("order_id"))
        if pedido_id is None:
            sem_pedido.append(revisao)
            continue

        data = _data_hora(revisao.get("review_creation_date"))
        if data is None:
            data = _data_hora(revisao.get("review_answer_timestamp"))
        anterior = por_pedido.get(pedido_id)
        if anterior is None:
            por_pedido[pedido_id] = (data, indice, revisao)
            continue

        duplicadas += 1
        data_anterior, indice_anterior, _ = anterior
        mais_recente = (
            (data is not None and data_anterior is None)
            or (
                data is not None
                and data_anterior is not None
                and data >= data_anterior
            )
            or (data is None and data_anterior is None and indice > indice_anterior)
        )
        if mais_recente:
            por_pedido[pedido_id] = (data, indice, revisao)

    selecionadas = [entrada[2] for entrada in por_pedido.values()]
    return selecionadas + sem_pedido, duplicadas, len(sem_pedido)


def amostrar_reviews_negativos(
    revisoes: list[Record], limite: int = 250, semente: int = 2026
) -> tuple[list[Record], dict[str, object]]:
    """Cria uma amostra reproduzível de reviews 1–2 com comentário não vazio."""
    if limite < 1:
        raise ValueError("O limite da amostra deve ser maior que zero.")

    revisoes_atuais, duplicadas, sem_pedido = _revisoes_mais_recentes(revisoes)
    elegiveis = [
        revisao
        for revisao in revisoes_atuais
        if (nota := _numero(revisao.get("review_score"))) is not None
        and nota in {1, 2}
        and isinstance(revisao.get("review_comment_message"), str)
        and bool(str(revisao["review_comment_message"]).strip())
    ]
    elegiveis.sort(
        key=lambda revisao: (
            _id(revisao.get("order_id")) or "",
            _id(revisao.get("review_id")) or "",
        )
    )
    if len(elegiveis) > limite:
        selecionadas = Random(semente).sample(elegiveis, limite)
        selecionadas.sort(
            key=lambda revisao: (
                _id(revisao.get("order_id")) or "",
                _id(revisao.get("review_id")) or "",
            )
        )
    else:
        selecionadas = elegiveis

    return selecionadas, {
        "regra": "uma avaliação mais recente por pedido; notas 1–2 com comentário",
        "elegiveis": len(elegiveis),
        "enviadas_ao_agente": len(selecionadas),
        "limite": limite,
        "semente_reprodutivel": semente,
        "reviews_duplicados_removidos": duplicadas,
        "reviews_sem_order_id": sem_pedido,
        "validacao_manual_necessaria": min(30, len(selecionadas)),
    }


def _calcular_cenarios_recompra(contexto: dict[str, object]) -> dict[str, object] | None:
    """Calcula cenários somente com premissas explícitas aprovadas pelo usuário.

    O Tech Challenge pede um business case, mas não fornece ticket, uplift ou base
    anual suficientes para inventar uma projeção.
    """
    premissas = contexto.get("premissas_business_case")
    if premissas is None:
        return None
    if not _is_record(premissas):
        raise ValueError("'premissas_business_case' deve ser um objeto JSON.")

    clientes_ano = _numero(premissas.get("clientes_por_ano"))
    ticket_medio = _numero(premissas.get("ticket_medio"))
    variacoes = premissas.get("delta_recompra")
    if clientes_ano is None or clientes_ano < 0:
        raise ValueError("'clientes_por_ano' deve ser um número não negativo.")
    if ticket_medio is None or ticket_medio <= 0:
        raise ValueError("'ticket_medio' deve ser um número positivo.")
    if not _is_record(variacoes):
        raise ValueError("'delta_recompra' deve conter três cenários em taxa decimal.")

    cenarios: dict[str, float] = {}
    for nome in ("conservador", "base", "otimista"):
        variacao = _numero(variacoes.get(nome))
        if variacao is None or not 0 <= variacao <= 1:
            raise ValueError(
                f"O cenário '{nome}' deve ser uma variação de recompra entre 0 e 1."
            )
        cenarios[nome] = round(clientes_ano * variacao * ticket_medio, 2)

    return {
        "receita_bruta_incremental_estimada": cenarios,
        "formula": "clientes_por_ano × delta_recompra × ticket_medio",
        "premissas_fornecidas": {
            "clientes_por_ano": clientes_ano,
            "ticket_medio": ticket_medio,
            "delta_recompra": variacoes,
        },
        "limite": "Estimativa de receita bruta, não margem, lucro ou ROI; não inclui custos.",
    }


def calcular_indicadores(contexto: dict[str, object]) -> dict[str, object]:
    """Calcula linhas de base reproduzíveis a partir das tabelas recebidas.

    A função conecta os temas de logística, avaliações, recompra e escala do caso
    Olist, mas mantém associação como descrição e não afirma causalidade.
    """
    dados: dict[str, list[Record] | None] = {
        tabela: _registros(contexto, tabela) for tabela in TABELAS_OLIST
    }
    pedidos = dados["orders"]
    revisoes = dados["order_reviews"]
    clientes = dados["customers"]
    itens = dados["order_items"]

    # O perfil começa pela cobertura das oito tabelas para que ausência de dados
    # não seja confundida com um resultado igual a zero.
    ausentes = sorted(tabela for tabela, linhas in dados.items() if linhas is None)
    indicadores: dict[str, object] = {
        "tabelas_carregadas": sorted(
            tabela for tabela, linhas in dados.items() if linhas is not None
        ),
        "tabelas_ausentes": ausentes,
    }
    # Esses avisos acompanham os resultados porque o histórico Olist é limitado e
    # não contém custos nem contatos; sem o contexto, KPIs podem ser mal interpretados.
    alertas_qualidade = [
        "O guia descreve o dataset Olist como histórico de 2016 a 2018; valide o "
        "período real carregado antes de comparar tendências.",
        "Os meses inicial e final podem estar incompletos; não os compare como "
        "períodos cheios sem validar a cobertura.",
        "O dataset não contém custos internos nem registros reais de atendimento; "
        "não estime ROI ou contatos reais sem premissas externas documentadas.",
        "Não atribua atrasos a vendedores ou transportadoras sem dados que comprovem "
        "a responsabilidade.",
    ]

    # O estado vem do cadastro do cliente; ele permite comparar rotas regionais
    # sem inferir localização a partir de CEPs incompletos.
    estado_por_cliente: dict[str, str] = {}
    if clientes is not None:
        estado_por_cliente = {
            cliente_id: estado
            for cliente in clientes
            if (cliente_id := _id(cliente.get("customer_id"))) is not None
            and (estado := _id(cliente.get("customer_state"))) is not None
        }

    # O calendário usa a data de compra e deixa explícitos os limites observados.
    if pedidos is None:
        indicadores["escala"] = None
    else:
        pedidos_por_mes: dict[str, int] = defaultdict(int)
        datas_compra = [
            data
            for pedido in pedidos
            if (data := _data_hora(pedido.get("order_purchase_timestamp"))) is not None
        ]
        for data in datas_compra:
            pedidos_por_mes[data.strftime("%Y-%m")] += 1
        indicadores["escala"] = {
            "pedidos_observados": len(pedidos),
            "pedidos_por_mes": dict(sorted(pedidos_por_mes.items())),
            "primeira_data_de_compra": min(datas_compra).isoformat()
            if datas_compra
            else None,
            "ultima_data_de_compra": max(datas_compra).isoformat()
            if datas_compra
            else None,
            "meses_de_borda_podem_ser_parciais": True,
        }

    # Atraso é calculado apenas para pedidos entregues com as duas datas presentes.
    # Assim, pedidos em trânsito ou sem datas não viram atrasos presumidos.
    pedidos_atrasados: set[str] = set()
    pedidos_cancelados: set[str] = set()
    situacao_entrega_por_pedido: dict[str, str] = {}
    resumo_logistica: dict[str, object] | None = None
    estatisticas_estado: dict[str, dict[str, int]] = defaultdict(
        lambda: {"entregues_comparaveis": 0, "atrasados": 0}
    )
    pedidos_por_id: dict[str, Record] = {}
    total_entregues_com_datas = 0
    datas_invalidas = 0
    if pedidos is None:
        resumo_logistica = None
        indicadores["logistica"] = resumo_logistica
        indicadores["automacao"] = None
    else:
        for pedido in pedidos:
            pedido_id = _id(pedido.get("order_id"))
            if pedido_id is not None:
                pedidos_por_id[pedido_id] = pedido
            status = str(pedido.get("order_status", "")).strip().lower()
            if pedido_id is not None and status in {"canceled", "cancelled"}:
                pedidos_cancelados.add(pedido_id)
            if status != "delivered":
                continue

            entregue = _data_hora(pedido.get("order_delivered_customer_date"))
            estimado = _data_hora(pedido.get("order_estimated_delivery_date"))
            if entregue is None or estimado is None:
                datas_invalidas += 1
                continue

            total_entregues_com_datas += 1
            atrasado = entregue > estimado
            if pedido_id is not None:
                situacao_entrega_por_pedido[pedido_id] = (
                    "atrasado" if atrasado else "no_prazo"
                )
                if atrasado:
                    pedidos_atrasados.add(pedido_id)

                cliente_id = _id(pedido.get("customer_id"))
                estado = estado_por_cliente.get(cliente_id or "")
                if estado is not None:
                    estatisticas_estado[estado]["entregues_comparaveis"] += 1
                    estatisticas_estado[estado]["atrasados"] += int(atrasado)

        resumo_logistica = {
            "entregues_com_datas_comparaveis": total_entregues_com_datas,
            "entregues_atrasados": len(pedidos_atrasados),
            "percentual_atrasado": round(
                len(pedidos_atrasados) / total_entregues_com_datas * 100, 2
            )
            if total_entregues_com_datas
            else None,
            "entregues_sem_datas_validas": datas_invalidas,
            "definicao": "entrega real posterior à data estimada, entre entregues comparáveis",
            "atraso_por_estado": {
                estado: {
                    "entregues_comparaveis": metricas["entregues_comparaveis"],
                    "atrasados": metricas["atrasados"],
                    "percentual_atrasado": round(
                        metricas["atrasados"]
                        / metricas["entregues_comparaveis"]
                        * 100,
                        2,
                    )
                    if metricas["entregues_comparaveis"]
                    else None,
                }
                for estado, metricas in sorted(estatisticas_estado.items())
            },
        }
        indicadores["logistica"] = resumo_logistica

    # Uma avaliação por pedido evita duplicatas; reviews sem order_id são
    # mantidos e sinalizados porque não podem ser associados com segurança.
    revisoes_atuais: list[Record] | None = None
    pedidos_com_nota_baixa: set[str] = set()
    if revisoes is None:
        indicadores["reviews"] = None
    else:
        revisoes_atuais, duplicadas, sem_pedido = _revisoes_mais_recentes(revisoes)
        distribuicao = {str(nota): 0 for nota in range(1, 6)}
        notas: list[float] = []
        com_comentario = 0
        notas_por_prazo: dict[str, list[float]] = {
            "atrasado": [],
            "no_prazo": [],
        }
        for revisao in revisoes_atuais:
            nota = _numero(revisao.get("review_score"))
            if nota is not None and 1 <= nota <= 5:
                notas.append(nota)
                pedido_id = _id(revisao.get("order_id"))
                situacao = situacao_entrega_por_pedido.get(pedido_id or "")
                if situacao is not None:
                    notas_por_prazo[situacao].append(nota)
                if nota.is_integer():
                    distribuicao[str(int(nota))] += 1
                if nota <= 2:
                    pedido_id = _id(revisao.get("order_id"))
                    if pedido_id is not None:
                        pedidos_com_nota_baixa.add(pedido_id)

            comentario = revisao.get("review_comment_message")
            if isinstance(comentario, str) and comentario.strip():
                com_comentario += 1

        indicadores["reviews"] = {
            "avaliacoes_apos_deduplicacao": len(revisoes_atuais),
            "duplicatas_de_pedido_removidas": duplicadas,
            "avaliacoes_sem_order_id": sem_pedido,
            "distribuicao_de_notas": distribuicao,
            "nota_media": round(sum(notas) / len(notas), 2) if notas else None,
            "notas_1_ou_2": sum(nota <= 2 for nota in notas),
            "avaliacoes_com_comentario": com_comentario,
            "percentual_com_comentario": round(
                com_comentario / len(revisoes_atuais) * 100, 2
            )
            if revisoes_atuais
            else None,
        }
        if resumo_logistica is not None:
            resumo_logistica["nota_media_review_por_entrega"] = {
                situacao: {
                    "nota_media": round(sum(valores) / len(valores), 2)
                    if valores
                    else None,
                    "reviews_com_entrega_comparavel": len(valores),
                }
                for situacao, valores in notas_por_prazo.items()
            }
            resumo_logistica["interpretacao_da_relacao"] = (
                "Associação descritiva, não prova causalidade entre atraso e nota."
            )

    # Recompra usa customer_unique_id, pois customer_id muda entre pedidos.
    # Essa chave liga pedidos do mesmo consumidor sem confundir cadastros distintos.
    if pedidos is None or clientes is None:
        indicadores["retencao"] = None
    else:
        cliente_unico_por_id = {
            cliente_id: cliente_unico_id
            for cliente in clientes
            if (cliente_id := _id(cliente.get("customer_id"))) is not None
            and (cliente_unico_id := _id(cliente.get("customer_unique_id"))) is not None
        }
        pedidos_por_cliente: dict[str, set[str]] = defaultdict(set)
        for pedido in pedidos:
            cliente_unico_id = cliente_unico_por_id.get(
                _id(pedido.get("customer_id")) or ""
            )
            pedido_id = _id(pedido.get("order_id"))
            if cliente_unico_id is not None and pedido_id is not None:
                pedidos_por_cliente[cliente_unico_id].add(pedido_id)

        total_clientes = len(pedidos_por_cliente)
        clientes_recompra = sum(
            len(ids_pedido) >= 2 for ids_pedido in pedidos_por_cliente.values()
        )
        indicadores["retencao"] = {
            "clientes_unicos_observados": total_clientes,
            "clientes_com_dois_ou_mais_pedidos": clientes_recompra,
            "taxa_observada_de_recompra_percentual": round(
                clientes_recompra / total_clientes * 100, 2
            )
            if total_clientes
            else None,
            "chave_de_cliente": "customer_unique_id",
            "alerta_janela": "A janela observada não prova recompra em 180 dias sem análise de coorte.",
        }

    # O volume de contatos não existe no dataset. Este conjunto deduplicado é
    # apenas uma proxy de pedidos potencialmente problemáticos, nunca contatos reais.
    if pedidos is not None:
        sinais = pedidos_atrasados | pedidos_com_nota_baixa | pedidos_cancelados
        sinais_incluidos = ["entregas comparáveis posteriores à data estimada"]
        if revisoes is not None:
            sinais_incluidos.append("review mais recente com nota 1 ou 2")
        sinais_incluidos.append("pedido cancelado")
        sinais_por_mes: dict[str, int] = defaultdict(int)
        for pedido_id in sinais:
            pedido = pedidos_por_id.get(pedido_id)
            data_compra = (
                _data_hora(pedido.get("order_purchase_timestamp"))
                if pedido is not None
                else None
            )
            if data_compra is not None:
                sinais_por_mes[data_compra.strftime("%Y-%m")] += 1
        indicadores["automacao"] = {
            "pedidos_com_sinal_potencial_de_contato": len(sinais),
            "sinais_incluidos": sinais_incluidos,
            "pedidos_com_sinal_por_mes": dict(sorted(sinais_por_mes.items())),
            "interpretacao": "proxy deduplicada; não representa contatos efetivamente recebidos",
        }

    # Para métricas de vendedor, itens do mesmo pedido contam como um pedido só.
    if itens is None:
        indicadores["vendedores"] = None
    else:
        pedidos_por_vendedor: dict[str, set[str]] = defaultdict(set)
        for item in itens:
            vendedor_id = _id(item.get("seller_id"))
            pedido_id = _id(item.get("order_id"))
            if vendedor_id is not None and pedido_id is not None:
                pedidos_por_vendedor[vendedor_id].add(pedido_id)

        minimo_pedidos = 30
        indicadores["vendedores"] = {
            "vendedores_observados": len(pedidos_por_vendedor),
            "vendedores_com_amostra_minima": sum(
                len(pedidos_vendedor) >= minimo_pedidos
                for pedidos_vendedor in pedidos_por_vendedor.values()
            ),
            "minimo_de_pedidos_para_comparacao": minimo_pedidos,
            "alerta": "Evite ranquear amostras pequenas; atraso não prova culpa do vendedor.",
        }

    indicadores["qualidade_dos_dados"] = {
        "tabelas_ausentes": ausentes,
        "alertas": alertas_qualidade,
    }
    # O business case permanece indisponível até que o grupo declare as três
    # premissas; o código não inventa uplift, ticket ou base anual de clientes.
    indicadores["business_case_recompra"] = _calcular_cenarios_recompra(contexto)
    return indicadores

