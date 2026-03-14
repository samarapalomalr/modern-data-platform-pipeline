import os
import pandas as pd
import streamlit as st
import plotly.express as px

# ---------------------------------
# Configuração da página
# ---------------------------------

st.set_page_config(
    page_title="Modern Data Platform Dashboard",
    layout="wide",
    page_icon="📊"
)

st.title("📊 Modern Data Platform Dashboard")

# ---------------------------------
# Caminhos dos dados
# ---------------------------------

BASE_DIR = os.path.dirname(__file__)
ANALYTICS_PATH = os.path.abspath(os.path.join(BASE_DIR, "../storage/analytics"))

# ---------------------------------
# Carregar dados
# ---------------------------------

@st.cache_data
def load_data():
    orders = pd.read_csv(os.path.join(ANALYTICS_PATH, "orders_analytics.csv"))
    customers = pd.read_csv(os.path.join(ANALYTICS_PATH, "customer_metrics.csv"))
    products = pd.read_csv(os.path.join(ANALYTICS_PATH, "product_metrics.csv"))
    categories = pd.read_csv(os.path.join(ANALYTICS_PATH, "category_metrics.csv"))
    return orders, customers, products, categories

orders, customers, products, categories = load_data()

# ---------------------------------
# KPIs
# ---------------------------------

total_sales = orders["total_price"].sum()
total_orders = orders["order_id"].nunique()
avg_delivery = orders["delivery_time_days"].mean()
avg_review = orders["review_score"].mean()

col1, col2, col3, col4 = st.columns(4)

col1.metric("💰 Total Sales", f"${total_sales:,.0f}")
col2.metric("📦 Total Orders", f"{total_orders:,}")
col3.metric("🚚 Avg Delivery (days)", f"{avg_delivery:.1f}")
col4.metric("⭐ Avg Review", f"{avg_review:.2f}")

st.divider()

# ---------------------------------
# Filtro de categoria
# ---------------------------------

st.sidebar.header("Filters")

categories_list = orders["product_category_name"].dropna().unique()

selected_category = st.sidebar.selectbox(
    "Select category",
    ["All"] + sorted(categories_list.tolist())
)

if selected_category != "All":
    orders_filtered = orders[
        orders["product_category_name"] == selected_category
    ]
else:
    orders_filtered = orders

# ---------------------------------
# Vendas por categoria
# ---------------------------------

st.subheader("📦 Sales by Category")

top_categories = (
    categories.sort_values("total_sales", ascending=False)
    .head(10)
)

fig_categories = px.bar(
    top_categories,
    x="product_category_name",
    y="total_sales",
    color="total_sales",
    title="Top Categories by Revenue"
)

st.plotly_chart(fig_categories, use_container_width=True)

# ---------------------------------
# Top produtos
# ---------------------------------

st.subheader("🏆 Top Selling Products")

top_products = (
    products.sort_values("total_sales", ascending=False)
    .head(10)
)

fig_products = px.bar(
    top_products,
    x="product_id",
    y="total_sales",
    color="total_sales",
    title="Top 10 Products by Sales"
)

st.plotly_chart(fig_products, use_container_width=True)

# ---------------------------------
# Top clientes
# ---------------------------------

st.subheader("👑 Top Customers")

top_customers = (
    customers.sort_values("total_spent", ascending=False)
    .head(10)
)

fig_customers = px.bar(
    top_customers,
    x="customer_id",
    y="total_spent",
    color="total_spent",
    title="Top Customers by Revenue"
)

st.plotly_chart(fig_customers, use_container_width=True)

# ---------------------------------
# Distribuição de avaliações
# ---------------------------------

st.subheader("⭐ Review Score Distribution")

review_distribution = (
    orders_filtered["review_score"]
    .value_counts()
    .sort_index()
    .reset_index()
)

review_distribution.columns = ["review_score", "count"]

fig_reviews = px.bar(
    review_distribution,
    x="review_score",
    y="count",
    title="Customer Review Distribution"
)

st.plotly_chart(fig_reviews, use_container_width=True)

# ---------------------------------
# Tabela exploratória
# ---------------------------------

st.subheader("🔎 Explore Orders Data")

st.dataframe(
    orders_filtered.head(100),
    use_container_width=True
)