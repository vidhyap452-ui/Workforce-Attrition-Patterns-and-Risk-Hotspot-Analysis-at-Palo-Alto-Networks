"""
Workforce Attrition Patterns and Risk Hotspot Analysis
Palo Alto Networks — Streamlit Dashboard
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Resolve paths relative to this script's own folder, not the process's
# working directory (Streamlit Cloud runs from the repo root, which breaks
# plain relative paths like "attrition_data.csv" if app.py lives in a subfolder).
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_PATH = os.path.join(APP_DIR, "attrition_data.csv")

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Palo Alto Networks | Attrition Risk Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
@st.cache_data
def load_data(path=DEFAULT_DATA_PATH):
    df = pd.read_csv(path)
    df["AttritionLabel"] = df["Attrition"].map({1: "Left", 0: "Stayed"})

    # Age buckets
    age_bins = [17, 25, 35, 45, 55, 65]
    age_labels = ["18-25", "26-35", "36-45", "46-55", "56-65"]
    df["AgeGroup"] = pd.cut(df["Age"], bins=age_bins, labels=age_labels)

    # Tenure buckets
    tenure_bins = [-1, 2, 5, 10, 15, 100]
    tenure_labels = ["0-2 yrs (Early)", "3-5 yrs", "6-10 yrs (Mid)", "11-15 yrs", "15+ yrs (Senior)"]
    df["TenureBucket"] = pd.cut(df["YearsAtCompany"], bins=tenure_bins, labels=tenure_labels)

    return df

if os.path.exists(DEFAULT_DATA_PATH):
    df_raw = load_data()
else:
    st.sidebar.warning(
        f"Couldn't find `attrition_data.csv` next to app.py "
        f"(looked in `{APP_DIR}`). Upload it below."
    )
    uploaded = st.sidebar.file_uploader("Upload attrition_data.csv", type="csv")
    if uploaded is None:
        st.title("Workforce Attrition Patterns & Risk Hotspot Analysis")
        st.info("👈 Upload `attrition_data.csv` in the sidebar to load the dashboard.")
        st.stop()
    df_raw = load_data(uploaded)

def attrition_rate(frame):
    if len(frame) == 0:
        return 0.0
    return round(100 * frame["Attrition"].mean(), 1)

# ---------------------------------------------------------------------------
# Sidebar — filters
# ---------------------------------------------------------------------------
st.sidebar.title("🛡️ Filters")
st.sidebar.caption("Slice the workforce to explore attrition hotspots")

departments = sorted(df_raw["Department"].unique())
sel_departments = st.sidebar.multiselect("Department", departments, default=departments)

roles_available = sorted(df_raw[df_raw["Department"].isin(sel_departments)]["JobRole"].unique())
sel_roles = st.sidebar.multiselect("Job Role", roles_available, default=roles_available)

min_ten, max_ten = int(df_raw["YearsAtCompany"].min()), int(df_raw["YearsAtCompany"].max())
sel_tenure = st.sidebar.slider("Years at Company (tenure range)", min_ten, max_ten, (min_ten, max_ten))

travel_options = sorted(df_raw["BusinessTravel"].unique())
sel_travel = st.sidebar.multiselect("Business Travel", travel_options, default=travel_options)

overtime_choice = st.sidebar.radio("OverTime", ["All", "Yes", "No"], horizontal=True)

sel_gender = st.sidebar.multiselect("Gender", sorted(df_raw["Gender"].unique()), default=sorted(df_raw["Gender"].unique()))

st.sidebar.markdown("---")
if st.sidebar.button("Reset filters"):
    st.rerun()

# ---------------------------------------------------------------------------
# Apply filters
# ---------------------------------------------------------------------------
df = df_raw[
    df_raw["Department"].isin(sel_departments)
    & df_raw["JobRole"].isin(sel_roles)
    & df_raw["YearsAtCompany"].between(sel_tenure[0], sel_tenure[1])
    & df_raw["BusinessTravel"].isin(sel_travel)
    & df_raw["Gender"].isin(sel_gender)
]
if overtime_choice != "All":
    df = df[df["OverTime"] == overtime_choice]

# ---------------------------------------------------------------------------
# Header + KPIs
# ---------------------------------------------------------------------------
st.title("Workforce Attrition Patterns & Risk Hotspot Analysis")
st.caption("Palo Alto Networks · HR Analytics · Diagnostic Intelligence Dashboard")

if len(df) == 0:
    st.warning("No employees match the current filter selection. Adjust filters in the sidebar.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Employees (filtered)", f"{len(df):,}", f"of {len(df_raw):,} total")
k2.metric("Attrition Rate", f"{attrition_rate(df)}%",
          f"{round(attrition_rate(df) - attrition_rate(df_raw), 1)} pp vs overall")
k3.metric("Left", f"{int(df['Attrition'].sum()):,}")
k4.metric("Stayed", f"{int((1 - df['Attrition']).sum()):,}")
overtime_gap = attrition_rate(df[df["OverTime"] == "Yes"]) - attrition_rate(df[df["OverTime"] == "No"])
k5.metric("OverTime Attrition Gap", f"{round(overtime_gap, 1)} pp", help="Attrition rate: OverTime Yes minus No")

st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Attrition Overview",
    "🏢 Department & Role Heatmap",
    "🧑‍🤝‍🧑 Demographic Explorer",
    "⏳ Tenure & Workload",
])

# ---------------------------------------------------------------------------
# TAB 1 — Overview
# ---------------------------------------------------------------------------
with tab1:
    c1, c2 = st.columns([1, 1])

    with c1:
        st.subheader("Retained vs Exited")
        pie_df = df["AttritionLabel"].value_counts().reset_index()
        pie_df.columns = ["Status", "Count"]
        fig = px.pie(pie_df, names="Status", values="Count", hole=0.5,
                     color="Status", color_discrete_map={"Stayed": "#2E7D32", "Left": "#C62828"})
        fig.update_traces(textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Attrition Rate by Department")
        dept_rate = df.groupby("Department").apply(
            lambda x: attrition_rate(x), include_groups=False
        ).reset_index(name="AttritionRate")
        dept_rate = dept_rate.sort_values("AttritionRate", ascending=False)
        fig = px.bar(dept_rate, x="Department", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Reds", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(yaxis_title="Attrition Rate (%)", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top Roles by Attrition Rate (min. 5 employees)")
    role_rate = df.groupby("JobRole").agg(
        Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
    ).reset_index()
    role_rate["AttritionRate"] = (role_rate["AttritionRate"] * 100).round(1)
    role_rate = role_rate[role_rate["Employees"] >= 5].sort_values("AttritionRate", ascending=False)
    fig = px.bar(role_rate, x="AttritionRate", y="JobRole", orientation="h", color="AttritionRate",
                 color_continuous_scale="Reds", text="AttritionRate")
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(yaxis_title="", xaxis_title="Attrition Rate (%)", coloraxis_showscale=False,
                       yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 2 — Department & Role Heatmap
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("Attrition Intensity: Department × Job Role")
    heat = df.groupby(["Department", "JobRole"]).agg(
        Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
    ).reset_index()
    heat["AttritionRate"] = (heat["AttritionRate"] * 100).round(1)
    pivot = heat.pivot(index="JobRole", columns="Department", values="AttritionRate")

    fig = px.imshow(pivot, text_auto=True, color_continuous_scale="Reds", aspect="auto",
                     labels=dict(color="Attrition Rate (%)"))
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("High-Risk Hotspots (Department-Role combos)")
    hotspots = heat[heat["Employees"] >= 3].sort_values("AttritionRate", ascending=False).head(10)
    st.dataframe(
        hotspots.rename(columns={"AttritionRate": "Attrition Rate (%)"}),
        use_container_width=True, hide_index=True,
    )

    st.subheader("Headcount vs Attrition Rate by Department")
    dept_summary = df.groupby("Department").agg(
        Employees=("Attrition", "size"), Exits=("Attrition", "sum")
    ).reset_index()
    dept_summary["AttritionRate"] = (dept_summary["Exits"] / dept_summary["Employees"] * 100).round(1)
    fig = go.Figure()
    fig.add_bar(x=dept_summary["Department"], y=dept_summary["Employees"], name="Headcount", marker_color="#90A4AE")
    fig.add_trace(go.Scatter(x=dept_summary["Department"], y=dept_summary["AttritionRate"],
                              name="Attrition Rate (%)", yaxis="y2", mode="lines+markers",
                              line=dict(color="#C62828", width=3)))
    fig.update_layout(
        yaxis=dict(title="Headcount"),
        yaxis2=dict(title="Attrition Rate (%)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 3 — Demographic Explorer
# ---------------------------------------------------------------------------
with tab3:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Attrition by Age Group")
        age_rate = df.groupby("AgeGroup", observed=True).agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        age_rate["AttritionRate"] = (age_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(age_rate, x="AgeGroup", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Blues", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Attrition by Marital Status")
        ms_rate = df.groupby("MaritalStatus").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        ms_rate["AttritionRate"] = (ms_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(ms_rate, x="MaritalStatus", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Purples", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Attrition by Gender")
        g_rate = df.groupby("Gender").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        g_rate["AttritionRate"] = (g_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(g_rate, x="Gender", y="AttritionRate", color="Gender", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(yaxis_title="Attrition Rate (%)", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Attrition by Education Field")
        ef_rate = df.groupby("EducationField").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        ef_rate["AttritionRate"] = (ef_rate["AttritionRate"] * 100).round(1)
        ef_rate = ef_rate.sort_values("AttritionRate", ascending=False)
        fig = px.bar(ef_rate, x="EducationField", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Oranges", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Education Level vs Attrition")
    edu_map = {1: "Below College", 2: "College", 3: "Bachelor", 4: "Master", 5: "Doctor"}
    df_edu = df.copy()
    df_edu["EducationLabel"] = df_edu["Education"].map(edu_map)
    edu_rate = df_edu.groupby("EducationLabel").agg(
        Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
    ).reset_index()
    edu_rate["AttritionRate"] = (edu_rate["AttritionRate"] * 100).round(1)
    order = ["Below College", "College", "Bachelor", "Master", "Doctor"]
    edu_rate["EducationLabel"] = pd.Categorical(edu_rate["EducationLabel"], categories=order, ordered=True)
    edu_rate = edu_rate.sort_values("EducationLabel")
    fig = px.line(edu_rate, x="EducationLabel", y="AttritionRate", markers=True)
    fig.update_layout(yaxis_title="Attrition Rate (%)", xaxis_title="Education Level")
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 4 — Tenure & Workload
# ---------------------------------------------------------------------------
with tab4:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Attrition by Tenure Bucket")
        ten_rate = df.groupby("TenureBucket", observed=True).agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        ten_rate["AttritionRate"] = (ten_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(ten_rate, x="TenureBucket", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Teal", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("OverTime vs Attrition")
        ot_rate = df.groupby("OverTime").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        ot_rate["AttritionRate"] = (ot_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(ot_rate, x="OverTime", y="AttritionRate", color="OverTime",
                     color_discrete_map={"Yes": "#C62828", "No": "#2E7D32"}, text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(yaxis_title="Attrition Rate (%)", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Business Travel Frequency vs Attrition")
        bt_rate = df.groupby("BusinessTravel").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        bt_rate["AttritionRate"] = (bt_rate["AttritionRate"] * 100).round(1)
        fig = px.bar(bt_rate, x="BusinessTravel", y="AttritionRate", color="AttritionRate",
                     color_continuous_scale="Reds", text="AttritionRate")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Years Since Last Promotion vs Attrition")
        promo_rate = df.groupby("YearsSinceLastPromotion").agg(
            Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
        ).reset_index()
        promo_rate["AttritionRate"] = (promo_rate["AttritionRate"] * 100).round(1)
        fig = px.line(promo_rate, x="YearsSinceLastPromotion", y="AttritionRate", markers=True)
        fig.update_layout(yaxis_title="Attrition Rate (%)", xaxis_title="Years Since Last Promotion")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Distance From Home vs Attrition")
    dist_bins = [-1, 5, 10, 15, 20, 30]
    dist_labels = ["0-5", "6-10", "11-15", "16-20", "21-30"]
    df_dist = df.copy()
    df_dist["DistanceBucket"] = pd.cut(df_dist["DistanceFromHome"], bins=dist_bins, labels=dist_labels)
    dist_rate = df_dist.groupby("DistanceBucket", observed=True).agg(
        Employees=("Attrition", "size"), AttritionRate=("Attrition", "mean")
    ).reset_index()
    dist_rate["AttritionRate"] = (dist_rate["AttritionRate"] * 100).round(1)
    fig = px.bar(dist_rate, x="DistanceBucket", y="AttritionRate", color="AttritionRate",
                 color_continuous_scale="Sunset", text="AttritionRate")
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(coloraxis_showscale=False, yaxis_title="Attrition Rate (%)",
                       xaxis_title="Distance From Home (miles)")
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("---")
st.caption(
    "Workforce Attrition Patterns and Risk Hotspot Analysis · Unified Mentor × Palo Alto Networks · "
    "Diagnostic HR analytics dashboard — foundational intelligence for evidence-driven workforce management."
)
