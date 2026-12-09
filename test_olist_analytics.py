import unittest

from olist_analytics import amostrar_reviews_negativos, calcular_indicadores


class OlistAnalyticsTests(unittest.TestCase):
    def test_baselines_use_latest_review_and_stable_customer_identity(self) -> None:
        indicadores = calcular_indicadores(
            {
                "orders": [
                    {
                        "order_id": "o1",
                        "customer_id": "c1",
                        "order_status": "delivered",
                        "order_purchase_timestamp": "2018-01-01",
                        "order_delivered_customer_date": "2018-01-10",
                        "order_estimated_delivery_date": "2018-01-08",
                    },
                    {
                        "order_id": "o2",
                        "customer_id": "c2",
                        "order_status": "delivered",
                        "order_purchase_timestamp": "2018-02-01",
                        "order_delivered_customer_date": "2018-02-05",
                        "order_estimated_delivery_date": "2018-02-06",
                    },
                    {
                        "order_id": "o3",
                        "customer_id": "c3",
                        "order_status": "canceled",
                        "order_purchase_timestamp": "2018-03-01",
                    },
                ],
                "customers": [
                    {
                        "customer_id": "c1",
                        "customer_unique_id": "u1",
                        "customer_state": "SP",
                    },
                    {
                        "customer_id": "c2",
                        "customer_unique_id": "u1",
                        "customer_state": "SP",
                    },
                    {
                        "customer_id": "c3",
                        "customer_unique_id": "u2",
                        "customer_state": "RJ",
                    },
                ],
                "order_reviews": [
                    {
                        "review_id": "r1-old",
                        "order_id": "o1",
                        "review_score": 1,
                        "review_comment_message": "old",
                        "review_creation_date": "2018-01-11",
                    },
                    {
                        "review_id": "r1-new",
                        "order_id": "o1",
                        "review_score": 2,
                        "review_comment_message": "late",
                        "review_creation_date": "2018-01-12",
                    },
                    {
                        "review_id": "r2",
                        "order_id": "o2",
                        "review_score": 5,
                        "review_comment_message": "",
                    },
                    {
                        "review_id": "r3",
                        "order_id": "o3",
                        "review_score": 1,
                        "review_comment_message": "broken",
                    },
                ],
                "order_items": [
                    {"order_id": f"o{index}", "seller_id": "s1"}
                    for index in range(1, 31)
                ],
            }
        )

        self.assertEqual(indicadores["logistica"]["entregues_atrasados"], 1)
        self.assertEqual(indicadores["logistica"]["percentual_atrasado"], 50.0)
        self.assertEqual(
            indicadores["logistica"]["nota_media_review_por_entrega"]["atrasado"][
                "nota_media"
            ],
            2.0,
        )
        self.assertEqual(
            indicadores["logistica"]["atraso_por_estado"]["SP"]["percentual_atrasado"],
            50.0,
        )
        self.assertEqual(indicadores["reviews"]["duplicatas_de_pedido_removidas"], 1)
        self.assertEqual(indicadores["reviews"]["avaliacoes_apos_deduplicacao"], 3)
        self.assertEqual(indicadores["reviews"]["nota_media"], 2.67)
        self.assertEqual(
            indicadores["retencao"]["taxa_observada_de_recompra_percentual"],
            50.0,
        )
        self.assertEqual(
            indicadores["automacao"]["pedidos_com_sinal_potencial_de_contato"],
            2,
        )
        self.assertEqual(indicadores["vendedores"]["vendedores_com_amostra_minima"], 1)

    def test_absent_tables_are_reported_as_unavailable_not_zero(self) -> None:
        indicadores = calcular_indicadores({})

        self.assertIsNone(indicadores["logistica"])
        self.assertIsNone(indicadores["reviews"])
        self.assertIsNone(indicadores["retencao"])
        self.assertEqual(len(indicadores["qualidade_dos_dados"]["tabelas_ausentes"]), 8)

    def test_invalid_table_rows_fail_with_the_table_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "orders"):
            calcular_indicadores({"orders": [{"order_id": "o1"}, "invalid row"]})

    def test_business_case_uses_only_declared_assumptions(self) -> None:
        self.assertIsNone(calcular_indicadores({})["business_case_recompra"])

        indicadores = calcular_indicadores(
            {
                "premissas_business_case": {
                    "clientes_por_ano": 1000,
                    "ticket_medio": 200,
                    "delta_recompra": {
                        "conservador": 0.01,
                        "base": 0.02,
                        "otimista": 0.03,
                    },
                }
            }
        )

        self.assertEqual(
            indicadores["business_case_recompra"]["receita_bruta_incremental_estimada"],
            {"conservador": 2000, "base": 4000, "otimista": 6000},
        )
        self.assertIn("não inclui custos", indicadores["business_case_recompra"]["limite"])

    def test_business_case_rejects_missing_or_invalid_scenarios(self) -> None:
        with self.assertRaisesRegex(ValueError, "ticket_medio"):
            calcular_indicadores(
                {
                    "premissas_business_case": {
                        "clientes_por_ano": 100,
                        "ticket_medio": 0,
                        "delta_recompra": {},
                    }
                }
            )

    def test_negative_review_sample_is_reproducible_and_requires_human_check(self) -> None:
        reviews = [
            {
                "review_id": str(index),
                "order_id": str(index),
                "review_score": 1,
                "review_comment_message": f"Review {index}",
            }
            for index in range(300)
        ]

        first, metadata = amostrar_reviews_negativos(reviews, limite=250)
        second, _ = amostrar_reviews_negativos(reviews, limite=250)

        self.assertEqual(first, second)
        self.assertEqual(len(first), 250)
        self.assertEqual(metadata["elegiveis"], 300)
        self.assertEqual(metadata["validacao_manual_necessaria"], 30)


if __name__ == "__main__":
    unittest.main()
