
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Nassau Candy Profitability Dashboard",
    page_icon="🍫",
    layout="wide"
)

st.title("🍫 Nassau Candy Distributor")
st.subheader("Product Profitability & Business Performance Dashboard")

st.markdown(
    "Analyze product profitability, division performance, "
    "cost structure and factory-level business performance."
)

# ==========================================
# 2. LOAD DATA
# ==========================================

@st.cache_data
def load_data():

    # CSV file is in the same folder as app.py
    file_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "Nassau_Candy_Cleaned.csv"
    )

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            "Nassau_Candy_Cleaned.csv not found. "
            "Upload the cleaned CSV into the same GitHub folder as app.py."
        )

    data = pd.read_csv(file_path)

    data.columns = data.columns.str.strip().str.lower()

    required_columns = [
        "order_date",
        "sales",
        "units",
        "gross_profit",
        "cost",
        "product_name",
        "division",
        "order_id",
        "region"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    data["order_date"] = pd.to_datetime(
        data["order_date"], errors="coerce"
    )

    numeric_cols = [
        "sales", "units", "gross_profit", "cost"
    ]

    for col in numeric_cols:
        data[col] = pd.to_numeric(
            data[col], errors="coerce"
        )

    data = data.dropna(
        subset=[
            "order_date", "sales", "units",
            "gross_profit", "cost"
        ]
    )

    data = data[
        (data["sales"] > 0) &
        (data["units"] > 0)
    ].copy()

    data["product_name"] = (
        data["product_name"].astype(str).str.strip()
    )

    data["division"] = (
        data["division"].astype(str).str.strip()
    )

    data["region"] = (
        data["region"].astype(str).str.strip()
    )

    data["gross_margin"] = (
        data["gross_profit"] / data["sales"] * 100
    )

    data["profit_per_unit"] = (
        data["gross_profit"] / data["units"]
    )

    return data


try:
    df = load_data()

except Exception as e:
    st.error(f"Dataset loading error: {e}")
    st.stop()

if df.empty:
    st.warning("No valid records available.")
    st.stop()


# ==========================================
# 3. SIDEBAR FILTERS
# ==========================================

st.sidebar.title("Dashboard Filters")

divisions = ["All"] + sorted(
    df["division"].dropna().unique().tolist()
)

selected_division = st.sidebar.selectbox(
    "Select Division",
    divisions
)

products = ["All"] + sorted(
    df["product_name"].dropna().unique().tolist()
)

selected_product = st.sidebar.selectbox(
    "Search Product",
    products
)

min_margin = st.sidebar.slider(
    "Minimum Gross Margin (%)",
    min_value=0,
    max_value=100,
    value=0
)

min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)


# ==========================================
# 4. APPLY FILTERS
# ==========================================

filtered_df = df.copy()

if selected_division != "All":
    filtered_df = filtered_df[
        filtered_df["division"] == selected_division
    ]

if selected_product != "All":
    filtered_df = filtered_df[
        filtered_df["product_name"] == selected_product
    ]

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:

    filtered_df = filtered_df[
        (filtered_df["order_date"].dt.date >= date_range[0]) &
        (filtered_df["order_date"].dt.date <= date_range[1])
    ]

if min_margin > 0:
    filtered_df = filtered_df[
        filtered_df["gross_margin"] >= min_margin
    ]

if filtered_df.empty:
    st.warning("No data available for selected filters.")
    st.stop()


# ==========================================
# 5. BUSINESS OVERVIEW
# ==========================================

st.header("Business Overview")

total_sales = filtered_df["sales"].sum()
total_profit = filtered_df["gross_profit"].sum()
total_cost = filtered_df["cost"].sum()
total_units = filtered_df["units"].sum()

total_orders = filtered_df["order_id"].nunique()

overall_margin = (
    total_profit / total_sales * 100
    if total_sales else 0
)

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Revenue", f"{total_sales:,.2f}")
c2.metric("Gross Profit", f"{total_profit:,.2f}")
c3.metric("Total Cost", f"{total_cost:,.2f}")
c4.metric("Units Sold", f"{total_units:,.0f}")
c5.metric("Gross Margin", f"{overall_margin:.2f}%")

st.divider()


# ==========================================
# 6. PRODUCT PROFITABILITY
# ==========================================

st.header("1. Product Profitability Overview")

product_analysis = filtered_df.groupby(
    "product_name"
).agg(
    sales=("sales", "sum"),
    gross_profit=("gross_profit", "sum"),
    cost=("cost", "sum"),
    units=("units", "sum")
).reset_index()

product_analysis["gross_margin"] = (
    product_analysis["gross_profit"] /
    product_analysis["sales"] * 100
)

product_analysis["profit_per_unit"] = (
    product_analysis["gross_profit"] /
    product_analysis["units"]
)

product_analysis["revenue_contribution"] = (
    product_analysis["sales"] / total_sales * 100
)

product_analysis["profit_contribution"] = (
    product_analysis["gross_profit"] / total_profit * 100
    if total_profit else 0
)

col1, col2 = st.columns(2)

with col1:
    top_profit = product_analysis.nlargest(
        10, "gross_profit"
    )

    fig = px.bar(
        top_profit,
        x="gross_profit",
        y="product_name",
        orientation="h",
        color="gross_profit",
        title="Top 10 Products by Gross Profit"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:
    top_margin = product_analysis.nlargest(
        10, "gross_margin"
    )

    fig = px.bar(
        top_margin,
        x="gross_margin",
        y="product_name",
        orientation="h",
        color="gross_margin",
        title="Top 10 Products by Gross Margin (%)"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)

st.subheader("Product Profitability Details")

st.dataframe(
    product_analysis.sort_values(
        "gross_profit", ascending=False
    ).round(2),
    use_container_width=True
)


# ==========================================
# 7. DIVISION PERFORMANCE
# ==========================================

st.header("2. Division Performance")

division_analysis = filtered_df.groupby(
    "division"
).agg(
    sales=("sales", "sum"),
    gross_profit=("gross_profit", "sum"),
    cost=("cost", "sum"),
    units=("units", "sum")
).reset_index()

division_analysis["gross_margin"] = (
    division_analysis["gross_profit"] /
    division_analysis["sales"] * 100
)

col1, col2 = st.columns(2)

with col1:
    fig = px.bar(
        division_analysis,
        x="division",
        y=["sales", "gross_profit"],
        barmode="group",
        title="Revenue vs Gross Profit by Division"
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.bar(
        division_analysis,
        x="division",
        y="gross_margin",
        color="gross_margin",
        title="Gross Margin by Division (%)"
    )

    st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    division_analysis.round(2),
    use_container_width=True
)


# ==========================================
# 8. COST VS MARGIN DIAGNOSTICS
# ==========================================

st.header("3. Cost vs Margin Diagnostics")

fig = px.scatter(
    filtered_df,
    x="sales",
    y="cost",
    color="division",
    size="units",
    hover_name="product_name",
    title="Cost vs Sales Analysis"
)

st.plotly_chart(fig, use_container_width=True)

risk_df = product_analysis.copy()

risk_df["Risk Status"] = np.select(
    [
        risk_df["gross_margin"] < 20,
        risk_df["gross_margin"] < 40,
        risk_df["gross_margin"] < 50
    ],
    [
        "Critical",
        "High Risk",
        "Moderate Risk"
    ],
    default="Healthy"
)

st.subheader("Product Margin Risk Assessment")

st.dataframe(
    risk_df[
        [
            "product_name",
            "sales",
            "gross_profit",
            "gross_margin",
            "Risk Status"
        ]
    ].sort_values("gross_margin").round(2),
    use_container_width=True
)


# ==========================================
# 9. PROFIT CONCENTRATION / PARETO
# ==========================================

st.header("4. Profit Concentration Analysis")

pareto = product_analysis.sort_values(
    "gross_profit", ascending=False
).copy()

if pareto["gross_profit"].sum() != 0:
    pareto["cumulative_profit"] = (
        pareto["gross_profit"].cumsum() /
        pareto["gross_profit"].sum() * 100
    )
else:
    pareto["cumulative_profit"] = 0

fig = px.bar(
    pareto,
    x="product_name",
    y="gross_profit",
    title="Product-wise Profit Contribution"
)

fig.add_scatter(
    x=pareto["product_name"],
    y=pareto["cumulative_profit"],
    mode="lines+markers",
    name="Cumulative Profit (%)",
    yaxis="y2"
)

fig.update_layout(
    yaxis2=dict(
        title="Cumulative Profit (%)",
        overlaying="y",
        side="right",
        range=[0, 105]
    ),
    xaxis_tickangle=-45
)

st.plotly_chart(fig, use_container_width=True)

top3_share = (
    pareto.head(3)["gross_profit"].sum() /
    pareto["gross_profit"].sum() * 100
    if pareto["gross_profit"].sum() else 0
)

top5_share = (
    pareto.head(5)["gross_profit"].sum() /
    pareto["gross_profit"].sum() * 100
    if pareto["gross_profit"].sum() else 0
)

c1, c2 = st.columns(2)

c1.metric("Top 3 Products Profit Share", f"{top3_share:.2f}%")
c2.metric("Top 5 Products Profit Share", f"{top5_share:.2f}%")


# ==========================================
# 10. FACTORY PERFORMANCE
# ==========================================

st.header("5. Factory Performance")

product_factory = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar -Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Kazookles": "The Other Factory"
}

factory_df = filtered_df.copy()

factory_df["product_key"] = (
    factory_df["product_name"].str.casefold()
)

factory_mapping = {
    key.strip().casefold(): value
    for key, value in product_factory.items()
}

factory_df["factory"] = factory_df[
    "product_key"
].map(factory_mapping)

factory_analysis = factory_df.dropna(
    subset=["factory"]
).groupby(
    "factory"
).agg(
    sales=("sales", "sum"),
    gross_profit=("gross_profit", "sum"),
    cost=("cost", "sum"),
    units=("units", "sum")
).reset_index()

factory_analysis["profit_margin"] = np.where(
    factory_analysis["sales"] > 0,
    factory_analysis["gross_profit"] /
    factory_analysis["sales"] * 100,
    0
)

st.caption(
    "Factory-product mapping is based on the mapping supplied "
    "for this project."
)

st.dataframe(
    factory_analysis.round(2),
    use_container_width=True
)

fig = px.bar(
    factory_analysis,
    x="factory",
    y="gross_profit",
    color="profit_margin",
    title="Gross Profit by Factory"
)

st.plotly_chart(fig, use_container_width=True)


# ==========================================
# 11. FACTORY LOCATIONS MAP
# ==========================================

st.subheader("Factory Locations Map")

factory_locations = pd.DataFrame({
    "factory": [
        "Lot's O' Nuts",
        "Wicked Choccy's",
        "Sugar Shack",
        "Secret Factory",
        "The Other Factory"
    ],
    "latitude": [
        32.881893,
        32.076176,
        48.11914,
        41.446333,
        35.1175
    ],
    "longitude": [
        -111.768036,
        -81.088371,
        -96.18115,
        -90.565487,
        -89.971107
    ]
})

factory_map = factory_locations.merge(
    factory_analysis,
    on="factory",
    how="left"
)

numeric_map_cols = [
    "sales", "gross_profit", "cost",
    "units", "profit_margin"
]

factory_map[numeric_map_cols] = (
    factory_map[numeric_map_cols].fillna(0)
)

factory_map["marker_size"] = (
    factory_map["sales"].clip(lower=1)
)

fig = px.scatter_geo(
    factory_map,
    lat="latitude",
    lon="longitude",
    hover_name="factory",
    hover_data=[
        "sales", "gross_profit",
        "profit_margin", "latitude", "longitude"
    ],
    size="marker_size",
    color="profit_margin",
    projection="natural earth",
    title="Nassau Candy Factory Locations"
)

st.plotly_chart(fig, use_container_width=True)


# ==========================================
# 12. REGIONAL PERFORMANCE
# ==========================================

st.header("6. Regional Performance")

region_analysis = filtered_df.groupby(
    "region"
).agg(
    sales=("sales", "sum"),
    gross_profit=("gross_profit", "sum"),
    orders=("order_id", "nunique")
).reset_index()

fig = px.bar(
    region_analysis,
    x="region",
    y="sales",
    color="gross_profit",
    title="Regional Sales and Profit Performance"
)

st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    region_analysis.round(2),
    use_container_width=True
)


# ==========================================
# 13. MONTHLY BUSINESS TREND
# ==========================================

st.header("7. Monthly Business Trend")

monthly = filtered_df.copy()

monthly["month"] = (
    monthly["order_date"]
    .dt.to_period("M")
    .astype(str)
)

monthly_analysis = monthly.groupby(
    "month"
).agg(
    sales=("sales", "sum"),
    gross_profit=("gross_profit", "sum")
).reset_index()

fig = px.line(
    monthly_analysis,
    x="month",
    y=["sales", "gross_profit"],
    markers=True,
    title="Monthly Sales and Gross Profit Trend"
)

st.plotly_chart(fig, use_container_width=True)


# ==========================================
# 14. DOWNLOAD ANALYSIS
# ==========================================

st.header("8. Download Analysis")

product_csv = product_analysis.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Product Profitability Report",
    data=product_csv,
    file_name="Nassau_Product_Profitability.csv",
    mime="text/csv"
)

factory_csv = factory_analysis.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Factory Performance Report",
    data=factory_csv,
    file_name="Nassau_Factory_Performance.csv",
    mime="text/csv"
)

division_csv = division_analysis.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Division Performance Report",
    data=division_csv,
    file_name="Nassau_Division_Performance.csv",
    mime="text/csv"
)


# ==========================================
# 15. FOOTER
# ==========================================

st.divider()

st.success(
    "Nassau Candy Profitability Dashboard Loaded Successfully!"
)

st.caption(
    "Data-driven analysis for product profitability "
    "and business performance."
)
