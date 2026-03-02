import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
import os

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="PMS Overdue Jobs Dashboard",
    page_icon="🚢",
    layout="wide",
)

DEFAULT_CSV = "attached_assets/pms_overdue_scrape_1770538280111.csv"
DEFAULT_XLSX = "attached_assets/Vessels_Using_Jibe_08022026_1770538255352.xlsx"

def parse_overdue_data(df):
    df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y", dayfirst=True)
    df["Total Overdue"] = df["Non Critical Jobs Overdue"] + df["Critical Jobs Overdue"]
    return df

st.title("PMS Overdue Jobs — Visual Analysis")

with st.sidebar:
    st.header("Data Upload")
    st.markdown("Upload your own files or use the pre-loaded defaults.")

    uploaded_csv = st.file_uploader("Upload Overdue Jobs CSV", type=["csv"], key="csv_upload")
    uploaded_xlsx = st.file_uploader("Upload Fleet Vessel Registry (Excel)", type=["xlsx", "xls"], key="xlsx_upload")

if uploaded_csv is not None:
    df_overdue = parse_overdue_data(pd.read_csv(uploaded_csv))
elif os.path.exists(DEFAULT_CSV):
    df_overdue = parse_overdue_data(pd.read_csv(DEFAULT_CSV))
else:
    df_overdue = None

if uploaded_xlsx is not None:
    df_fleet = pd.read_excel(uploaded_xlsx, engine="openpyxl")
elif os.path.exists(DEFAULT_XLSX):
    df_fleet = pd.read_excel(DEFAULT_XLSX, engine="openpyxl")
else:
    df_fleet = None

if df_overdue is None:
    st.warning("Please upload the Overdue Jobs CSV file using the sidebar to get started.")
    st.stop()

st.markdown("---")

col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
latest_date = df_overdue["Date"].max()
latest = df_overdue[df_overdue["Date"] == latest_date]

with col_kpi1:
    st.metric("Total Vessels (Latest)", f"{latest['Vessel Name'].nunique()}")
with col_kpi2:
    st.metric("Total Non-Critical Overdue", f"{latest['Non Critical Jobs Overdue'].sum():,}")
with col_kpi3:
    st.metric("Total Critical Overdue", f"{latest['Critical Jobs Overdue'].sum():,}")
with col_kpi4:
    st.metric("Snapshot Dates", f"{df_overdue['Date'].nunique()}")

st.markdown("---")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Trend Over Time",
    "Fleet-Level Analysis",
    "Top Vessels",
    "Vessel Deep Dive",
    "Date Comparison",
])

with tab1:
    st.subheader("Overdue Jobs Trend Across Dates")

    trend = df_overdue.groupby("Date").agg(
        non_critical=("Non Critical Jobs Overdue", "sum"),
        critical=("Critical Jobs Overdue", "sum"),
        vessel_count=("Vessel Name", "nunique"),
    ).reset_index()
    trend["avg_non_critical"] = (trend["non_critical"] / trend["vessel_count"]).round(0).astype(int)
    trend["avg_critical"] = (trend["critical"] / trend["vessel_count"]).round(0).astype(int)

    col1, col2 = st.columns(2)

    with col1:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(x=trend["Date"], y=trend["non_critical"], name="Non-Critical Overdue", marker_color="#636EFA"),
            secondary_y=False,
        )
        fig.add_trace(
            go.Bar(x=trend["Date"], y=trend["critical"], name="Critical Overdue", marker_color="#EF553B"),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(x=trend["Date"], y=trend["vessel_count"], name="Vessel Count", mode="lines+markers", line=dict(color="#00CC96", width=3)),
            secondary_y=True,
        )
        fig.update_layout(title="Total Overdue Jobs by Date", barmode="group", height=450, legend=dict(orientation="h", y=-0.2))
        fig.update_yaxes(title_text="Jobs Count", secondary_y=False)
        fig.update_yaxes(title_text="Vessel Count", secondary_y=True)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=trend["Date"], y=trend["avg_non_critical"], name="Avg Non-Critical / Vessel", mode="lines+markers", line=dict(color="#636EFA", width=3)))
        fig2.add_trace(go.Scatter(x=trend["Date"], y=trend["avg_critical"], name="Avg Critical / Vessel", mode="lines+markers", line=dict(color="#EF553B", width=3)))
        fig2.update_layout(title="Average Overdue Jobs Per Vessel", height=450, legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Critical vs Non-Critical Split Over Time")
    trend_melt = trend.melt(id_vars=["Date"], value_vars=["non_critical", "critical"], var_name="Type", value_name="Count")
    trend_melt["Type"] = trend_melt["Type"].map({"non_critical": "Non-Critical", "critical": "Critical"})
    fig3 = px.area(trend_melt, x="Date", y="Count", color="Type", color_discrete_map={"Non-Critical": "#636EFA", "Critical": "#EF553B"}, title="Stacked Area — Overdue Jobs Over Time")
    fig3.update_layout(height=400)
    st.plotly_chart(fig3, use_container_width=True)

with tab2:
    st.subheader("Fleet-Level Overdue Analysis")

    date_options = sorted(df_overdue["Date"].unique())
    selected_date = st.selectbox("Select Date", date_options, index=len(date_options) - 1, format_func=lambda x: pd.Timestamp(x).strftime("%d-%b-%Y"), key="fleet_date")

    df_sel = df_overdue[df_overdue["Date"] == selected_date]

    fleet_agg = df_sel.groupby("Fleet").agg(
        total_non_critical=("Non Critical Jobs Overdue", "sum"),
        total_critical=("Critical Jobs Overdue", "sum"),
        vessel_count=("Vessel Name", "nunique"),
        avg_non_critical=("Non Critical Jobs Overdue", "mean"),
        avg_critical=("Critical Jobs Overdue", "mean"),
    ).reset_index()
    fleet_agg["avg_non_critical"] = fleet_agg["avg_non_critical"].round(0).astype(int)
    fleet_agg["avg_critical"] = fleet_agg["avg_critical"].round(0).astype(int)
    fleet_agg["total_overdue"] = fleet_agg["total_non_critical"] + fleet_agg["total_critical"]
    fleet_agg = fleet_agg.sort_values("total_overdue", ascending=True)

    col1, col2 = st.columns(2)

    with col1:
        fig = go.Figure()
        fig.add_trace(go.Bar(y=fleet_agg["Fleet"], x=fleet_agg["total_non_critical"], name="Non-Critical", orientation="h", marker_color="#636EFA"))
        fig.add_trace(go.Bar(y=fleet_agg["Fleet"], x=fleet_agg["total_critical"], name="Critical", orientation="h", marker_color="#EF553B"))
        fig.update_layout(title="Total Overdue Jobs by Fleet", barmode="stack", height=max(500, len(fleet_agg) * 22), legend=dict(orientation="h", y=1.05))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.scatter(
            fleet_agg, x="avg_non_critical", y="avg_critical", size="vessel_count",
            hover_name="Fleet", color="total_overdue",
            color_continuous_scale="RdYlGn_r",
            title="Fleet Risk Map — Avg Critical vs Non-Critical",
            labels={"avg_non_critical": "Avg Non-Critical Overdue", "avg_critical": "Avg Critical Overdue"},
        )
        fig2.update_layout(height=500)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Fleet Comparison — Critical Jobs Heatmap")
    if df_overdue["Date"].nunique() > 1:
        pivot = df_overdue.groupby(["Date", "Fleet"])["Critical Jobs Overdue"].sum().reset_index()
        pivot_table = pivot.pivot(index="Fleet", columns="Date", values="Critical Jobs Overdue").fillna(0)
        pivot_table.columns = [pd.Timestamp(c).strftime("%d-%b-%Y") for c in pivot_table.columns]
        top_fleets = pivot_table.sum(axis=1).nlargest(20).index
        pivot_table = pivot_table.loc[top_fleets]
        fig3 = px.imshow(pivot_table, color_continuous_scale="YlOrRd", aspect="auto", title="Critical Jobs Heatmap — Top 20 Fleets Across Dates")
        fig3.update_layout(height=600)
        st.plotly_chart(fig3, use_container_width=True)

with tab3:
    st.subheader("Top Vessels by Overdue Jobs")

    date_options_v = sorted(df_overdue["Date"].unique())
    selected_date_v = st.selectbox("Select Date", date_options_v, index=len(date_options_v) - 1, format_func=lambda x: pd.Timestamp(x).strftime("%d-%b-%Y"), key="vessel_date")
    top_n = st.slider("Number of vessels to show", 10, 50, 20)

    df_sel_v = df_overdue[df_overdue["Date"] == selected_date_v]

    col1, col2 = st.columns(2)

    with col1:
        top_nc = df_sel_v.nlargest(top_n, "Non Critical Jobs Overdue").sort_values("Non Critical Jobs Overdue", ascending=True)
        fig = px.bar(top_nc, y="Vessel Name", x="Non Critical Jobs Overdue", orientation="h", color="Fleet", title=f"Top {top_n} — Non-Critical Overdue")
        fig.update_layout(height=max(500, top_n * 25), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        top_c = df_sel_v.nlargest(top_n, "Critical Jobs Overdue").sort_values("Critical Jobs Overdue", ascending=True)
        fig2 = px.bar(top_c, y="Vessel Name", x="Critical Jobs Overdue", orientation="h", color="Fleet", title=f"Top {top_n} — Critical Overdue", color_discrete_sequence=px.colors.qualitative.Set2)
        fig2.update_layout(height=max(500, top_n * 25), showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Distribution of Overdue Jobs")
    col3, col4 = st.columns(2)
    with col3:
        fig3 = px.histogram(df_sel_v, x="Non Critical Jobs Overdue", nbins=40, title="Distribution — Non-Critical Overdue", color_discrete_sequence=["#636EFA"])
        fig3.update_layout(height=400)
        st.plotly_chart(fig3, use_container_width=True)
    with col4:
        fig4 = px.histogram(df_sel_v, x="Critical Jobs Overdue", nbins=40, title="Distribution — Critical Overdue", color_discrete_sequence=["#EF553B"])
        fig4.update_layout(height=400)
        st.plotly_chart(fig4, use_container_width=True)

    st.subheader("Vessels with Zero Critical Overdue vs Those with Critical Issues")
    zero_critical = (df_sel_v["Critical Jobs Overdue"] == 0).sum()
    has_critical = (df_sel_v["Critical Jobs Overdue"] > 0).sum()
    fig5 = px.pie(
        values=[zero_critical, has_critical],
        names=["No Critical Overdue", "Has Critical Overdue"],
        title="Vessels — Critical Overdue Status",
        color_discrete_sequence=["#00CC96", "#EF553B"],
    )
    fig5.update_layout(height=400)
    st.plotly_chart(fig5, use_container_width=True)

with tab4:
    st.subheader("Vessel Deep Dive & Comparison")

    all_fleets = sorted(df_overdue["Fleet"].unique())
    selected_fleets = st.multiselect("Filter by Fleet(s)", all_fleets, default=[], key="dd_fleets", placeholder="All fleets (select to filter)")

    if selected_fleets:
        available_vessels = sorted(df_overdue[df_overdue["Fleet"].isin(selected_fleets)]["Vessel Name"].unique())
    else:
        available_vessels = sorted(df_overdue["Vessel Name"].unique())

    selected_vessels = st.multiselect("Select Vessel(s) to Compare", available_vessels, default=available_vessels[:1] if available_vessels else [], key="dd_vessels", placeholder="Choose one or more vessels")

    if not selected_vessels:
        st.info("Please select at least one vessel to view the analysis.")
    else:
        df_selected = df_overdue[df_overdue["Vessel Name"].isin(selected_vessels)].sort_values("Date")

        st.markdown("**Latest Snapshot — Selected Vessels:**")
        latest_sel = df_selected[df_selected["Date"] == df_selected["Date"].max()]
        kpi_cols = st.columns(min(len(selected_vessels), 4))
        for i, vessel in enumerate(selected_vessels):
            v_row = latest_sel[latest_sel["Vessel Name"] == vessel]
            with kpi_cols[i % len(kpi_cols)]:
                if not v_row.empty:
                    nc = int(v_row.iloc[0]["Non Critical Jobs Overdue"])
                    cr = int(v_row.iloc[0]["Critical Jobs Overdue"])
                    st.markdown(f"**{vessel}**")
                    st.caption(f"Fleet: {v_row.iloc[0]['Fleet']}")
                    st.metric("Non-Critical", f"{nc:,}")
                    st.metric("Critical", f"{cr:,}")

        if df_selected["Date"].nunique() > 1:
            st.subheader("Non-Critical Overdue — Trend Comparison")
            fig_nc = go.Figure()
            for vessel in selected_vessels:
                v_data = df_selected[df_selected["Vessel Name"] == vessel]
                fig_nc.add_trace(go.Scatter(x=v_data["Date"], y=v_data["Non Critical Jobs Overdue"], name=vessel, mode="lines+markers"))
            fig_nc.update_layout(height=450, legend=dict(orientation="h", y=-0.2), yaxis_title="Non-Critical Overdue")
            st.plotly_chart(fig_nc, use_container_width=True)

            st.subheader("Critical Overdue — Trend Comparison")
            fig_cr = go.Figure()
            for vessel in selected_vessels:
                v_data = df_selected[df_selected["Vessel Name"] == vessel]
                fig_cr.add_trace(go.Scatter(x=v_data["Date"], y=v_data["Critical Jobs Overdue"], name=vessel, mode="lines+markers"))
            fig_cr.update_layout(height=450, legend=dict(orientation="h", y=-0.2), yaxis_title="Critical Overdue")
            st.plotly_chart(fig_cr, use_container_width=True)

        if selected_fleets and len(selected_fleets) > 1:
            st.subheader("Fleet-Level Comparison — Aggregated Totals")
            fleet_comp = df_overdue[df_overdue["Fleet"].isin(selected_fleets)].groupby(["Date", "Fleet"]).agg(
                total_non_critical=("Non Critical Jobs Overdue", "sum"),
                total_critical=("Critical Jobs Overdue", "sum"),
            ).reset_index()

            col1, col2 = st.columns(2)
            with col1:
                fig_f1 = px.line(fleet_comp, x="Date", y="total_non_critical", color="Fleet", markers=True, title="Non-Critical Overdue by Fleet")
                fig_f1.update_layout(height=400, yaxis_title="Total Non-Critical")
                st.plotly_chart(fig_f1, use_container_width=True)
            with col2:
                fig_f2 = px.line(fleet_comp, x="Date", y="total_critical", color="Fleet", markers=True, title="Critical Overdue by Fleet")
                fig_f2.update_layout(height=400, yaxis_title="Total Critical")
                st.plotly_chart(fig_f2, use_container_width=True)

        st.subheader("Side-by-Side Latest Snapshot")
        date_options_dd = sorted(df_overdue["Date"].unique())
        selected_date_dd = st.selectbox("Select Date", date_options_dd, index=len(date_options_dd) - 1, format_func=lambda x: pd.Timestamp(x).strftime("%d-%b-%Y"), key="dd_date")
        snap = df_selected[df_selected["Date"] == selected_date_dd][["Fleet", "Vessel Name", "Non Critical Jobs Overdue", "Critical Jobs Overdue", "Total Overdue"]].sort_values("Total Overdue", ascending=False).reset_index(drop=True)

        if not snap.empty:
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(x=snap["Vessel Name"], y=snap["Non Critical Jobs Overdue"], name="Non-Critical", marker_color="#636EFA"))
            fig_bar.add_trace(go.Bar(x=snap["Vessel Name"], y=snap["Critical Jobs Overdue"], name="Critical", marker_color="#EF553B"))
            fig_bar.update_layout(barmode="group", title="Selected Vessels — Overdue Comparison", height=450, legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig_bar, use_container_width=True)

        st.subheader("Period-over-Period Changes")
        for vessel in selected_vessels:
            v_data = df_selected[df_selected["Vessel Name"] == vessel].sort_values("Date")
            if len(v_data) > 1:
                changes = v_data.set_index("Date")[["Non Critical Jobs Overdue", "Critical Jobs Overdue"]].diff().dropna()
                changes.index = changes.index.strftime("%Y-%m-%d")
                changes.columns = ["Non-Critical Change", "Critical Change"]
                changes = changes.astype(int)
                st.markdown(f"**{vessel}** ({v_data.iloc[0]['Fleet']})")
                st.dataframe(changes.style.map(lambda v: "color: red" if v > 0 else "color: green" if v < 0 else "", subset=["Non-Critical Change", "Critical Change"]), use_container_width=True)

        st.subheader("Raw Data — Selected Vessels")
        df_display = df_selected[["Date", "Fleet", "Vessel Name", "Non Critical Jobs Overdue", "Critical Jobs Overdue"]].sort_values(["Vessel Name", "Date"]).reset_index(drop=True).copy()
        df_display["Date"] = df_display["Date"].dt.strftime("%Y-%m-%d")
        st.dataframe(df_display, use_container_width=True)

with tab5:
    st.subheader("Compare Overdue Jobs Between Two Dates")
    
    date_options = sorted(df_overdue["Date"].unique())
    if len(date_options) < 2:
        st.info("At least two snapshot dates are required for comparison.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            date1 = st.selectbox("Select First Date (Baseline)", date_options, index=0, format_func=lambda x: pd.Timestamp(x).strftime("%d-%b-%Y"))
        with col2:
            date2 = st.selectbox("Select Second Date (Comparison)", date_options, index=len(date_options)-1, format_func=lambda x: pd.Timestamp(x).strftime("%d-%b-%Y"))
        
        df1 = df_overdue[df_overdue["Date"] == date1]
        df2 = df_overdue[df_overdue["Date"] == date2]
        
        # Total Level
        st.markdown("### 1. Total Level Comparison")
        t1_nc = int(df1["Non Critical Jobs Overdue"].sum())
        t1_c = int(df1["Critical Jobs Overdue"].sum())
        t2_nc = int(df2["Non Critical Jobs Overdue"].sum())
        t2_c = int(df2["Critical Jobs Overdue"].sum())
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Non-Critical (Baseline)", f"{t1_nc:,}")
        c2.metric("Non-Critical (Comparison)", f"{t2_nc:,}", f"{t2_nc - t1_nc:,}", delta_color="inverse")
        c3.metric("Critical (Baseline)", f"{t1_c:,}")
        c4.metric("Critical (Comparison)", f"{t2_c:,}", f"{t2_c - t1_c:,}", delta_color="inverse")
        
        # Fleet Level
        st.markdown("### 2. Fleet Level Comparison")
        f1 = df1.groupby("Fleet")[["Non Critical Jobs Overdue", "Critical Jobs Overdue"]].sum()
        f2 = df2.groupby("Fleet")[["Non Critical Jobs Overdue", "Critical Jobs Overdue"]].sum()
        
        fleet_diff = f2.subtract(f1, fill_value=0).reset_index()
        fleet_diff.columns = ["Fleet", "Non-Critical Change", "Critical Change"]
        
        # Calculate percentage changes
        def get_pct_change(current, previous):
            if previous == 0:
                return 100 if current > 0 else 0
            return (current - previous) / previous * 100

        fleet_stats = []
        for fleet in set(f1.index) | set(f2.index):
            prev_nc = f1.loc[fleet, "Non Critical Jobs Overdue"] if fleet in f1.index else 0
            curr_nc = f2.loc[fleet, "Non Critical Jobs Overdue"] if fleet in f2.index else 0
            prev_c = f1.loc[fleet, "Critical Jobs Overdue"] if fleet in f1.index else 0
            curr_c = f2.loc[fleet, "Critical Jobs Overdue"] if fleet in f2.index else 0
            
            # Handle potential Series if duplicate index exists (though groupby should prevent this)
            prev_nc = prev_nc.iloc[0] if isinstance(prev_nc, pd.Series) else prev_nc
            curr_nc = curr_nc.iloc[0] if isinstance(curr_nc, pd.Series) else curr_nc
            prev_c = prev_c.iloc[0] if isinstance(prev_c, pd.Series) else prev_c
            curr_c = curr_c.iloc[0] if isinstance(curr_c, pd.Series) else curr_c
            
            fleet_stats.append({
                "Fleet": fleet,
                f"Non-Critical ({pd.Timestamp(date1).strftime('%d-%b')})": int(prev_nc),
                f"Non-Critical ({pd.Timestamp(date2).strftime('%d-%b')})": int(curr_nc),
                "NC Change": int(curr_nc - prev_nc),
                f"Critical ({pd.Timestamp(date1).strftime('%d-%b')})": int(prev_c),
                f"Critical ({pd.Timestamp(date2).strftime('%d-%b')})": int(curr_c),
                "Critical Change": int(curr_c - prev_c),
            })
            
        fleet_df = pd.DataFrame(fleet_stats).sort_values(f"Critical ({pd.Timestamp(date2).strftime('%d-%b')})", ascending=False)
        
        st.dataframe(
            fleet_df.style.map(lambda v: "color: red" if v > 0 else "color: green" if v < 0 else "", 
                               subset=["NC Change", "Critical Change"]),
            use_container_width=True
        )
        
        # Vessel Level
        st.markdown("### 3. Vessel Level Comparison")
        v_fleet = st.selectbox("Filter Vessels by Fleet", ["All"] + sorted(df_overdue["Fleet"].unique().tolist()))
        
        v1 = df1.groupby("Vessel Name")[["Non Critical Jobs Overdue", "Critical Jobs Overdue"]].sum()
        v2 = df2.groupby("Vessel Name")[["Non Critical Jobs Overdue", "Critical Jobs Overdue"]].sum()
        
        if v_fleet != "All":
            v_list = df_overdue[df_overdue["Fleet"] == v_fleet]["Vessel Name"].unique()
            v1 = v1[v1.index.isin(v_list)]
            v2 = v2[v2.index.isin(v_list)]
            
        vessel_stats = []
        for vessel in set(v1.index) | set(v2.index):
            prev_nc = v1.loc[vessel, "Non Critical Jobs Overdue"] if vessel in v1.index else 0
            curr_nc = v2.loc[vessel, "Non Critical Jobs Overdue"] if vessel in v2.index else 0
            prev_c = v1.loc[vessel, "Critical Jobs Overdue"] if vessel in v1.index else 0
            curr_c = v2.loc[vessel, "Critical Jobs Overdue"] if vessel in v2.index else 0
            
            prev_nc = prev_nc.iloc[0] if isinstance(prev_nc, pd.Series) else prev_nc
            curr_nc = curr_nc.iloc[0] if isinstance(curr_nc, pd.Series) else curr_nc
            prev_c = prev_c.iloc[0] if isinstance(prev_c, pd.Series) else prev_c
            curr_c = curr_c.iloc[0] if isinstance(curr_c, pd.Series) else curr_c
            
            vessel_stats.append({
                "Vessel Name": vessel,
                f"Non-Critical ({pd.Timestamp(date1).strftime('%d-%b')})": int(prev_nc),
                f"Non-Critical ({pd.Timestamp(date2).strftime('%d-%b')})": int(curr_nc),
                "NC Change": int(curr_nc - prev_nc),
                f"Critical ({pd.Timestamp(date1).strftime('%d-%b')})": int(prev_c),
                f"Critical ({pd.Timestamp(date2).strftime('%d-%b')})": int(curr_c),
                "Critical Change": int(curr_c - prev_c),
            })
            
        vessel_df = pd.DataFrame(vessel_stats).sort_values(f"Critical ({pd.Timestamp(date2).strftime('%d-%b')})", ascending=False)
        
        st.dataframe(
            vessel_df.style.map(lambda v: "color: red" if v > 0 else "color: green" if v < 0 else "", 
                               subset=["NC Change", "Critical Change"]),
            use_container_width=True
        )
