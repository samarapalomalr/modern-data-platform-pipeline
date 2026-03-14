import os
import pandas as pd

# =====================================================
# FUNÇÕES REUTILIZÁVEIS (USADAS EM TESTES UNITÁRIOS)
# =====================================================

def calculate_ticket_average(order_items: pd.DataFrame) -> pd.Series:
    """
    Calcula o ticket médio por item (price + freight_value)
    Retorna uma Series alinhada ao DataFrame de entrada
    """
    return order_items["price"] + order_items["freight_value"]


def calculate_delivery_time(orders: pd.DataFrame) -> pd.Series:
    """
    Calcula o tempo de entrega em dias
    """
    delivery_time = (
        pd.to_datetime(orders["order_delivered_customer_date"])
        - pd.to_datetime(orders["order_purchase_timestamp"])
    )
    return delivery_time.dt.days


def calculate_product_sales(order_items: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula vendas totais por produto
    """
    df = order_items.copy()
    df["total_sales"] = df["price"] + df["freight_value"]

    return (
        df.groupby("product_id", as_index=False)
        .agg(total_sales=("total_sales", "sum"))
    )


def merge_orders_items_products(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    products: pd.DataFrame
) -> pd.DataFrame:
    """
    Merge de orders + order_items + products
    """
    return (
        orders
        .merge(order_items, on="order_id", how="left")
        .merge(products, on="product_id", how="left")
    )


def fill_missing_categories(products: pd.DataFrame) -> pd.DataFrame:
    """
    Preenche categorias nulas com 'unknown'
    """
    products = products.copy()
    products["product_category_name"] = products["product_category_name"].fillna("unknown")
    return products


# =====================================================
# PIPELINE PRINCIPAL
# =====================================================

def main():
    # Diretórios
    BASE_DIR = os.path.dirname(__file__)
    TRUSTED_PATH = os.path.abspath(os.path.join(BASE_DIR, "../storage/trusted"))
    ANALYTICS_PATH = os.path.abspath(os.path.join(BASE_DIR, "../storage/analytics"))

    os.makedirs(ANALYTICS_PATH, exist_ok=True)

    print("Iniciando transformação de dados...")

    # -------------------------------
    # Carrega dados limpos
    # -------------------------------
    customers = pd.read_csv(os.path.join(TRUSTED_PATH, "customers_clean.csv"))
    orders = pd.read_csv(os.path.join(TRUSTED_PATH, "orders_clean.csv"))
    order_items = pd.read_csv(os.path.join(TRUSTED_PATH, "order_items_clean.csv"))
    products = pd.read_csv(os.path.join(TRUSTED_PATH, "products_clean.csv"))
    sellers = pd.read_csv(os.path.join(TRUSTED_PATH, "sellers_clean.csv"))
    payments = pd.read_csv(os.path.join(TRUSTED_PATH, "payments_clean.csv"))
    reviews = pd.read_csv(os.path.join(TRUSTED_PATH, "reviews_clean.csv"))
    category_translation = pd.read_csv(
        os.path.join(TRUSTED_PATH, "category_translation_clean.csv")
    )

    # -------------------------------
    # Pré-processamentos
    # -------------------------------
    products = fill_missing_categories(products)

    payments_sum = (
        payments.groupby("order_id", as_index=False)
        .agg(payment_value=("payment_value", "sum"))
    )

    # -------------------------------
    # Merge principal
    # -------------------------------
    orders_merged = (
        orders
        .merge(customers, on="customer_id", how="left")
        .merge(payments_sum, on="order_id", how="left")
        .merge(order_items, on="order_id", how="left")
        .merge(products, on="product_id", how="left")
        .merge(sellers, on="seller_id", how="left")
        .merge(reviews[["order_id", "review_score"]], on="order_id", how="left")
    )

    # -------------------------------
    # Tradução de categorias
    # -------------------------------
    orders_merged = orders_merged.merge(
        category_translation.rename(columns={
            "product_category_name": "product_category_name_raw",
            "product_category_name_english": "product_category_name_en"
        }),
        left_on="product_category_name",
        right_on="product_category_name_raw",
        how="left"
    )

    orders_merged["product_category_name"] = (
        orders_merged["product_category_name_en"]
        .fillna(orders_merged["product_category_name"])
        .fillna("unknown")
    )

    orders_merged.drop(
        columns=["product_category_name_raw", "product_category_name_en"],
        errors="ignore",
        inplace=True
    )

    # -------------------------------
    # Métricas básicas
    # -------------------------------
    orders_merged["total_price"] = (
        orders_merged["price"] + orders_merged["freight_value"]
    )

    orders_merged["delivery_time_days"] = calculate_delivery_time(orders_merged)

    # -------------------------------
    # Salva analytics base
    # -------------------------------
    orders_merged.to_csv(
        os.path.join(ANALYTICS_PATH, "orders_analytics.csv"),
        index=False
    )
    print(f"orders_analytics.csv criado com {len(orders_merged)} registros")

    # -------------------------------
    # Métricas por cliente
    # -------------------------------
    customer_metrics = (
        orders_merged.groupby("customer_id", as_index=False)
        .agg(
            total_orders=("order_id", "nunique"),
            total_spent=("total_price", "sum"),
            avg_delivery_time=("delivery_time_days", "mean"),
            avg_review_score=("review_score", "mean")
        )
    )

    customer_metrics.to_csv(
        os.path.join(ANALYTICS_PATH, "customer_metrics.csv"),
        index=False
    )
    print(f"customer_metrics.csv criado com {len(customer_metrics)} registros")

    # -------------------------------
    # Métricas por produto
    # -------------------------------
    product_metrics = (
        orders_merged.groupby("product_id", as_index=False)
        .agg(
            total_sales=("total_price", "sum"),
            total_orders=("order_id", "nunique"),
            avg_review=("review_score", "mean")
        )
    )

    product_metrics.to_csv(
        os.path.join(ANALYTICS_PATH, "product_metrics.csv"),
        index=False
    )
    print(f"product_metrics.csv criado com {len(product_metrics)} registros")

    # -------------------------------
    # Métricas por categoria
    # -------------------------------
    category_metrics = (
        orders_merged.groupby("product_category_name", as_index=False)
        .agg(
            total_sales=("total_price", "sum"),
            total_orders=("order_id", "nunique"),
            avg_price=("price", "mean")
        )
    )

    category_metrics.to_csv(
        os.path.join(ANALYTICS_PATH, "category_metrics.csv"),
        index=False
    )
    print(f"category_metrics.csv criado com {len(category_metrics)} registros")

    print("Transformação de dados concluída com sucesso!")


# =====================================================
# EXECUÇÃO SEGURA
# =====================================================

if __name__ == "__main__":
    main()







