"""Dashboard analítico (Streamlit + Plotly), tema claro.

    streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import queries as q  # noqa: E402
from core.settings import Settings  # noqa: E402
from core.storage import read_json  # noqa: E402

st.set_page_config(page_title="Modern Data Platform · Olist", page_icon="📊", layout="wide")

PRIMARY = "#5B4BDB"
PALETTE = ["#5B4BDB", "#22B8CF", "#F59F00", "#E64980", "#40C057", "#845EF7", "#FA5252", "#15AABF"]
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = PALETTE

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1320px;}
[data-testid="stMetric"] {
  background: #FFFFFF; border: 1px solid #E8EAF3; border-radius: 16px;
  padding: 14px 16px; box-shadow: 0 1px 3px rgba(31,36,51,.05);
}
[data-testid="stMetricLabel"] p {color: #6B7186; font-weight: 600;}
[data-testid="stMetricValue"] {color: #1F2433; font-size: 1.55rem;}
[data-testid="stMetricValue"] > div {overflow: visible; text-overflow: clip;}
.hero h1 {margin: 0; font-size: 2rem;}
.hero p {color: #6B7186; margin: .2rem 0 0;}
.pill {display: inline-block; background: #EEEBFF; color: #4B3BC7; border-radius: 999px;
       padding: 3px 11px; font-size: .8rem; font-weight: 600; margin: .6rem .4rem 0 0;}
.insight {background: #FFF8E6; border: 1px solid #FFE3A3; border-radius: 14px; padding: 14px 18px; color: #5C4400;}
.card-title {font-weight: 700; color: #1F2433; margin: .2rem 0 .1rem;}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ formatação pt-BR
def num(v: float, dec: int = 0) -> str:
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def brl(v: float | None, compact: bool = True) -> str:
    if v is None or pd.isna(v):
        return "–"
    if compact and abs(v) >= 1e6:
        return f"R$ {num(v / 1e6, 2)} mi"
    if compact and abs(v) >= 1e4:
        return f"R$ {num(v / 1e3, 1)} mil"
    return f"R$ {num(v, 2)}"


def pct(v: float | None, dec: int = 1) -> str:
    return "–" if v is None or pd.isna(v) else f"{num(v * 100, dec)}%"


def delta_text(v: float | None) -> str | None:
    return None if v is None or pd.isna(v) else f"{'+' if v >= 0 else ''}{num(v * 100, 1)}%"


def chart(fig: go.Figure, height: int = 360) -> None:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), font=dict(family="Inter, sans-serif", size=13),
                      title_font=dict(size=15), legend=dict(orientation="h", y=-0.15))
    try:
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    except Exception:  # versões antigas do Streamlit
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def table(df: pd.DataFrame, **kwargs) -> None:
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


# ------------------------------------------------------------------ dados
@st.cache_data(show_spinner="Carregando a camada analytics...")
def load():
    f = q.load_facts(Settings.from_env())
    return f.orders, f.items, f.states


try:
    orders_all, items_all, centroids = load()
except FileNotFoundError:
    st.error("Ainda não há dados na camada analytics.")
    st.code("python -m pipeline.run_pipeline            # completo (~20 s)\n"
            "python -m pipeline.run_pipeline --sample 5000   # rápido", language="bash")
    st.stop()

settings = Settings.from_env()
last_run = read_json(settings.metadata_dir / "last_run.json", {}) or {}
quality = read_json(settings.metadata_dir / "quality_report.json", {}) or {}

# ------------------------------------------------------------------ filtros
months = q.months_available(orders_all)
default_start, default_end = q.default_period(orders_all)

with st.sidebar:
    st.markdown("## 📊 Filtros")
    start, end = st.select_slider("Período", options=months, value=(default_start, default_end),
                                  format_func=lambda m: pd.Period(m, "M").strftime("%m/%Y"))
    states = st.multiselect("Estados (UF do cliente)", sorted(orders_all["customer_state"].dropna().unique()),
                            placeholder="Todos")
    categories = st.multiselect("Categorias", sorted(orders_all["main_category"].dropna().unique()),
                                placeholder="Todas")
    st.divider()
    st.caption("**Fonte:** dataset público Olist (e-commerce brasileiro, 2016–2018).")
    if last_run:
        st.caption(f"**Última execução do pipeline:** {str(last_run.get('finished_at', ''))[:16].replace('T', ' ')} UTC"
                   f" · {last_run.get('status', '')}")

orders = q.filter_orders(orders_all, start, end, states, categories)
items = q.items_for(items_all, orders, categories)
k = q.kpis_with_delta(orders_all, start, end, states, categories)
cur, dlt = k["current"], k["delta"]

# ------------------------------------------------------------------ cabeçalho
fmt_month = lambda m: pd.Period(m, "M").strftime("%m/%Y")  # noqa: E731
st.markdown(
    f"""<div class="hero"><h1>📊 Modern Data Platform</h1>
    <p>Pipeline de dados ponta a ponta sobre o e-commerce Olist: ingestão, qualidade, modelagem e análise.</p>
    <span class="pill">🗓️ {fmt_month(start)} a {fmt_month(end)}</span>
    <span class="pill">📍 {', '.join(states) if states else 'Brasil inteiro'}</span>
    <span class="pill">🏷️ {len(categories) if categories else 'Todas as'} categoria{'s' if len(categories) != 1 else ''}</span>
    </div>""",
    unsafe_allow_html=True,
)
st.write("")

if orders.empty:
    st.warning("Nenhum pedido com esses filtros. Tente ampliar o período ou remover filtros.")
    st.stop()

tab_overview, tab_products, tab_customers, tab_quality = st.tabs(
    ["📈 Visão geral", "🛍️ Produtos & vendedores", "🚚 Clientes & entregas", "🧪 Qualidade & pipeline"])

# ================================================================== VISÃO GERAL
with tab_overview:
    c = st.columns(6)
    c[0].metric("Receita (GMV)", brl(cur["revenue"]), delta_text(dlt["revenue"]), help="Itens + frete, sem cancelados")
    c[1].metric("Pedidos", num(cur["orders"]), delta_text(dlt["orders"]))
    c[2].metric("Ticket médio", brl(cur["avg_ticket"], compact=False), delta_text(dlt["avg_ticket"]))
    c[3].metric("Clientes", num(cur["customers"]), delta_text(dlt["customers"]))
    c[4].metric("Entregas no prazo", pct(cur["on_time_rate"]), delta_text(dlt["on_time_rate"]))
    c[5].metric("Nota média", num(cur["avg_review"] or 0, 2) + " ★", delta_text(dlt["avg_review"]))
    if all(v is None for v in dlt.values()):
        st.caption("Variações aparecem quando existe um período anterior de mesmo tamanho para comparar.")
    else:
        ps, pe = k["previous_period"]
        st.caption(f"Variação em relação a {fmt_month(ps)} – {fmt_month(pe)}.")

    monthly = q.monthly(orders)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=monthly["purchase_month"], y=monthly["revenue"], name="Receita (R$)", marker_color=PRIMARY,
                hovertemplate="%{x}<br>R$ %{y:,.0f}<extra></extra>")
    fig.add_scatter(x=monthly["purchase_month"], y=monthly["orders"], name="Pedidos", mode="lines+markers",
                    line=dict(color="#F59F00", width=3), secondary_y=True)
    fig.update_layout(title="Receita e pedidos por mês", bargap=0.25)
    fig.update_yaxes(title_text="Receita (R$)", secondary_y=False, gridcolor="#EEF0F6")
    fig.update_yaxes(title_text="Pedidos", secondary_y=True, showgrid=False)
    chart(fig, 380)

    left, right = st.columns([1.35, 1])
    with left:
        st_df = q.states_summary(orders, centroids).dropna(subset=["lat", "lng"])
        fig = px.scatter_geo(
            st_df, lat="lat", lon="lng", size="revenue", color="on_time_rate", hover_name="customer_state",
            color_continuous_scale=["#FA5252", "#F59F00", "#40C057"], range_color=(0.75, 1.0), size_max=42,
            hover_data={"revenue": ":,.0f", "orders": True, "on_time_rate": ":.1%", "lat": False, "lng": False},
            labels={"on_time_rate": "No prazo", "revenue": "Receita", "orders": "Pedidos"},
            title="Receita por estado (cor = entregas no prazo)",
        )
        fig.update_geos(scope="south america", projection_type="mercator", lataxis_range=[-34, 6],
                        lonaxis_range=[-75, -33], showcountries=True, countrycolor="#CED4DA", showland=True,
                        landcolor="#F1F3F9", showocean=True, oceancolor="#FFFFFF", showframe=False)
        fig.update_layout(geo=dict(domain=dict(x=[0, 0.86])), coloraxis_colorbar=dict(len=0.8, thickness=12))
        chart(fig, 430)
    with right:
        pay = q.payment_mix(orders)
        fig = px.pie(pay, names="label", values="orders", hole=0.62, title="Forma de pagamento (pedidos)")
        fig.update_traces(textinfo="percent", sort=False)
        chart(fig, 430)

# ================================================================== PRODUTOS & VENDEDORES
with tab_products:
    cats = q.top_categories(items, orders, 12)
    left, right = st.columns([1.1, 1])
    with left:
        d = cats.sort_values("revenue")
        fig = px.bar(d, x="revenue", y="category_pt", orientation="h", title="Categorias que mais faturam",
                     text=d["revenue_share"].map(lambda v: pct(v)), labels={"revenue": "Receita (R$)", "category_pt": ""})
        fig.update_traces(marker_color=PRIMARY, textposition="outside", cliponaxis=False)
        chart(fig, 470)
    with right:
        all_cats = q.top_categories(items, orders, 40)
        fig = px.scatter(all_cats, x="avg_price", y="avg_review", size="revenue", color="revenue",
                         hover_name="category_pt", size_max=45, color_continuous_scale=["#C5BFF5", PRIMARY],
                         labels={"avg_price": "Preço médio (R$)", "avg_review": "Nota média", "revenue": "Receita"},
                         title="Preço × satisfação por categoria")
        fig.update_layout(coloraxis_showscale=False)
        chart(fig, 470)

    st.markdown('<p class="card-title">🏆 Vendedores com maior receita</p>', unsafe_allow_html=True)
    sellers = q.top_sellers(items, orders, 15)
    table(pd.DataFrame({
        "Vendedor": sellers["seller_id"].str[:8] + "…",
        "Cidade": sellers["seller_city"].str.title() + " / " + sellers["seller_state"],
        "Receita": sellers["revenue"].map(lambda v: brl(v, compact=False)),
        "Pedidos": sellers["orders"],
        "Categorias": sellers["categories"],
        "Nota média": sellers["avg_review"].round(2),
        "No prazo": sellers["on_time_rate"].map(pct),
    }))

# ================================================================== CLIENTES & ENTREGAS
with tab_customers:
    dr = q.delivery_vs_review(orders)
    if len(dr) >= 2:
        best, worst = dr.iloc[0], dr.iloc[-1]
        st.markdown(
            f'<div class="insight">💡 <b>Atraso derruba a satisfação:</b> pedidos "{worst["delay_bucket"].lower()}" '
            f'têm nota média <b>{num(worst["avg_review"], 2)}</b>, contra <b>{num(best["avg_review"], 2)}</b> '
            f'dos que chegam bem antes do prazo.</div>', unsafe_allow_html=True)
        st.write("")

    rec = q.customer_recurrence(orders)
    c = st.columns(4)
    c[0].metric("Tempo médio de entrega", f"{num(cur['avg_delivery_days'] or 0, 1)} dias", delta_text(dlt["avg_delivery_days"]),
                delta_color="inverse")
    c[1].metric("Frete sobre a receita", pct(cur["freight_share"]))
    c[2].metric("Clientes que compraram 2+ vezes", pct(rec["repeat_rate"], 2))
    c[3].metric("Avaliações 5 ★", pct(q.review_distribution(orders).set_index("score").loc[5, "share"]))

    left, right = st.columns(2)
    with left:
        colors = ["#40C057", "#82C91E", "#F59F00", "#FD7E14", "#FA5252"][: len(dr)]
        fig = px.bar(dr, x="delay_bucket", y="avg_review", text=dr["avg_review"].round(2),
                     labels={"delay_bucket": "", "avg_review": "Nota média"}, title="Nota média × atraso na entrega")
        fig.update_traces(marker_color=colors, textposition="outside", cliponaxis=False)
        fig.update_yaxes(range=[0, 5.3])
        chart(fig, 400)
    with right:
        rd = q.review_distribution(orders)
        fig = px.bar(rd, x="score", y="orders", text=rd["share"].map(lambda v: pct(v, 0)),
                     labels={"score": "Nota", "orders": "Pedidos"}, title="Distribuição das notas")
        fig.update_traces(marker_color=["#FA5252", "#FD7E14", "#F59F00", "#82C91E", "#40C057"],
                          textposition="outside", cliponaxis=False)
        chart(fig, 400)

    sd = q.states_summary(orders, centroids).sort_values("avg_delivery_days")
    fig = px.bar(sd, x="customer_state", y="avg_delivery_days", color="on_time_rate",
                 color_continuous_scale=["#FA5252", "#F59F00", "#40C057"], range_color=(0.75, 1.0),
                 labels={"customer_state": "UF", "avg_delivery_days": "Dias até a entrega", "on_time_rate": "No prazo"},
                 title="Tempo médio de entrega por estado")
    chart(fig, 380)

# ================================================================== QUALIDADE & PIPELINE
with tab_quality:
    st.markdown('<p class="card-title">Arquitetura do pipeline</p>', unsafe_allow_html=True)
    st.graphviz_chart("""
    digraph {
      rankdir=LR; bgcolor="transparent";
      node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#D0D4E4", fillcolor="#FFFFFF"];
      edge [color="#9AA0B8"];
      src [label="CSVs Olist\\n(9 fontes)", fillcolor="#F1F3F9"];
      raw [label="RAW\\ndados brutos + linhagem", fillcolor="#FFF4E0"];
      trusted [label="TRUSTED\\nlimpos e tipados", fillcolor="#E7F5FF"];
      dq [label="Qualidade\\n28 regras", shape=diamond, fillcolor="#FFF0F6"];
      analytics [label="ANALYTICS\\nfatos + agregados", fillcolor="#EBFBEE"];
      api [label="API FastAPI", fillcolor="#EEEBFF"];
      dash [label="Dashboard", fillcolor="#EEEBFF"];
      wh [label="DuckDB\\n(SQL)", fillcolor="#EEEBFF"];
      src -> raw -> trusted -> dq -> analytics; analytics -> api; analytics -> dash; analytics -> wh;
    }""")

    if quality:
        s = quality["summary"]
        c = st.columns(4)
        c[0].metric("Regras de qualidade", s["checks"])
        c[1].metric("✅ Aprovadas", s["passed"])
        c[2].metric("⚠️ Avisos", s["warnings"])
        c[3].metric("❌ Falhas", s["failed"])
        icon = {"passed": "✅", "warning": "⚠️", "failed": "❌"}
        res = pd.DataFrame(quality["results"])
        table(pd.DataFrame({
            "": res["status"].map(icon),
            "Regra": res["check"],
            "Descrição": res["description"],
            "Severidade": res["severity"],
            "Linhas com problema": res["failing_rows"],
            "Total": res["total_rows"],
        }), height=420)
    else:
        st.info("Relatório de qualidade ainda não gerado.")

    if last_run.get("steps"):
        st.markdown('<p class="card-title">Última execução</p>', unsafe_allow_html=True)
        steps = pd.DataFrame(last_run["steps"])
        fig = px.bar(steps, x="seconds", y="step", orientation="h", text=steps["seconds"].map(lambda v: f"{num(v, 1)} s"),
                     labels={"seconds": "segundos", "step": ""},
                     title=f"Duração por etapa · execução {last_run.get('run_id')} ({num(last_run.get('seconds', 0), 1)} s)")
        fig.update_traces(marker_color=PRIMARY, textposition="outside", cliponaxis=False)
        fig.update_yaxes(categoryorder="array", categoryarray=steps["step"].tolist()[::-1])
        chart(fig, 300)
