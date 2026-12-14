-- Consultas de exemplo no warehouse DuckDB gerado pelo pipeline
--   duckdb storage/warehouse.duckdb < sql/analytics_queries.sql

-- 1) Receita e ticket médio por mês
SELECT purchase_month, orders, ROUND(revenue, 2) AS revenue, ROUND(avg_ticket, 2) AS avg_ticket
FROM analytics.monthly_sales
ORDER BY purchase_month;

-- 2) Top 10 categorias e participação na receita
SELECT category_pt, ROUND(revenue, 2) AS revenue, ROUND(100 * revenue_share, 1) AS pct_receita
FROM analytics.category_metrics
ORDER BY revenue DESC
LIMIT 10;

-- 3) Quanto o atraso derruba a nota
SELECT delay_bucket, orders, ROUND(avg_review, 2) AS nota_media
FROM analytics.delivery_review;

-- 4) Estados com mais atraso (mínimo de 500 pedidos)
SELECT customer_state, orders, ROUND(100 * on_time_rate, 1) AS pct_no_prazo, ROUND(avg_delivery_days, 1) AS dias
FROM analytics.state_metrics
WHERE orders >= 500
ORDER BY on_time_rate;

-- 5) Recompra: clientes por segmento
SELECT segment, COUNT(*) AS clientes, ROUND(AVG(total_spent), 2) AS gasto_medio
FROM analytics.customer_metrics
GROUP BY segment
ORDER BY clientes DESC;

-- 6) Linhagem: linhas por camada
SELECT 'raw' AS camada, COUNT(*) AS pedidos FROM raw.orders
UNION ALL SELECT 'trusted', COUNT(*) FROM trusted.orders
UNION ALL SELECT 'analytics', COUNT(*) FROM analytics.fact_orders;
