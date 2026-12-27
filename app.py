import pandas as pd
import plotly.express as px
import streamlit as st

# @st.cache_data
# def load_explorer():
#     return pd.read_csv(D + "explorer.csv"), pd.read_csv(D + "explorer_customers.csv.gz")


# xdata, xcust = load_explorer()

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
D = "dashboard_data/"
kpi = pd.read_csv(D + "kpis.csv").set_index("period")
city = pd.read_csv(D + "city_night.csv")
gmv = pd.read_csv(D + "city_gmv.csv")
exp = pd.read_csv(D + "experiment.csv").set_index("group")
wk = pd.read_csv(D + "weekly.csv")
sc = pd.read_csv(D + "scenarios.csv")
fc = pd.read_csv(D + "forecast.csv")
sf = pd.read_csv(D + "store_forecast.csv")
cw = pd.read_csv(D + "city_waiver.csv")


@st.cache_data
def load_explorer():
    return pd.read_csv(D + "explorer.csv"), pd.read_csv(D + "explorer_customers.csv.gz")


xdata, xcust = load_explorer()

st.title("Zippto Night Owl: does midnight-to-4 AM delivery pay?")
st.caption("Delivered orders since launch (28 Sep to 22 Nov 2026), IST. Night store cost of ₹2,300 per store per night is included.")

st.info("**Verdict:** nights lose money as run today. The fee waiver adds orders but costs more than it earns. "
        "Keep nights, but end the waiver and test fewer night stores in Gurugram and Hyderabad.")

a, b, c, d = st.columns(4)
a.metric("Night contribution / order", f"₹{kpi.loc['night','cm_per_order']:.2f}")
b.metric("Day contribution / order", f"₹{kpi.loc['day','cm_per_order']:.2f}")
c.metric("Night total, 8 weeks", f"₹{kpi.loc['night','total_cm']/1e5:.1f} lakh")
d.metric("Night share of orders", f"{100*kpi.loc['night','orders']/kpi['orders'].sum():.1f}%")

# t1, t2, t3, t4, t5 = st.tabs(["Cities", "Fee waiver experiment", "Trend", "Scenarios", "Forecast"])
t1, t2, t3, t4, t5, t6 = st.tabs(["Cities", "Fee waiver experiment", "Trend", "Scenarios", "Forecast", "Explorer"])

with t1:
    l, r = st.columns(2)
    f = px.bar(city, x="city", y="cm_per_night_order", title="Contribution per night order (₹)", text_auto=".1f")
    l.plotly_chart(f, width="stretch")
    g = city.melt(id_vars="city", value_vars=["orders_per_store_night", "breakeven_orders_per_store_night"],
                  var_name="measure", value_name="orders")
    g["measure"] = g["measure"].map({"orders_per_store_night": "Actual", "breakeven_orders_per_store_night": "Break-even"})
    r.plotly_chart(px.bar(g, x="city", y="orders", color="measure", barmode="group",
                          title="Orders per store per night vs break-even"), width="stretch")
    st.dataframe(gmv.rename(columns={"net_gmv": "net GMV (₹)"}), hide_index=True)

with t2:
    lift = 100 * (exp.loc["free_delivery", "night_orders_per_user"] / exp.loc["control", "night_orders_per_user"] - 1)
    st.metric("Lift in night orders per assigned user", f"+{lift:.2f}%")
    st.dataframe(exp.reset_index(), hide_index=True)
    st.caption("Per user, since launch, over all assigned users (including users with zero orders). "
               "The waiver raises orders but lowers contribution per user. It tests the fee waiver, not night delivery.")

with t3:
    w = wk.melt(id_vars="wk", var_name="period", value_name="orders")
    st.plotly_chart(px.line(w[w.period == "night_orders"], x="wk", y="orders", markers=True,
                            title="Night orders per week since launch"), width="stretch")
    st.plotly_chart(px.line(w[w.period == "day_orders"], x="wk", y="orders", markers=True,
                            title="Day orders per week since launch"), width="stretch")

with t4:
    st.plotly_chart(px.bar(sc, x="scenario", y="total_cm", text_auto=".3s",
                           title="Night contribution over 8 weeks (₹), after store costs"), width="stretch")
    st.dataframe(sc, hide_index=True)
    st.caption("Fee scenarios scale each experiment group's behaviour to all 42,000 users.")

with t5:
    st.subheader("4-week night demand forecast (weeks 9 to 12)")
    st.caption("Base case: the average of the last 4 weeks, held flat. Low: the decline of the first 8 weeks continues. "
               "High: orders return to the weeks 2 to 4 level. It rests on only 8 weeks of data and cannot see festive or year-end effects.")
    pick = st.selectbox("City", ["All cities"] + sorted(fc["city"].unique()))
    base = fc if pick == "All cities" else fc[fc["city"] == pick]
    tot = base.groupby(["week", "kind"], as_index=False)[["low", "base", "high"]].sum()
    act = tot[tot["kind"] == "actual"]
    fut = tot[tot["kind"] == "forecast"]
    import plotly.graph_objects as go
    fig = go.Figure()
    fig.add_scatter(x=act["week"], y=act["base"], name="Actual", mode="lines+markers")
    fig.add_scatter(x=fut["week"], y=fut["high"], name="High", mode="lines", line=dict(dash="dot"))
    fig.add_scatter(x=fut["week"], y=fut["base"], name="Base", mode="lines+markers")
    fig.add_scatter(x=fut["week"], y=fut["low"], name="Low", mode="lines", line=dict(dash="dot"))
    fig.update_layout(title=f"Night orders per week: {pick}", xaxis_title="Week since launch", yaxis_title="Orders")
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Which night stores fall below break-even?** (orders per store per night, at the current fee mix)")
    show = sf if pick == "All cities" else sf[sf["city"] == pick]
    n_total = len(show)
    m1, m2, m3 = st.columns(3)
    m1.metric("Below break-even, low case", f"{int(show['below_low'].sum())} of {n_total}")
    m2.metric("Below break-even, base case", f"{int(show['below_base'].sum())} of {n_total}")
    m3.metric("Below break-even, high case", f"{int(show['below_high'].sum())} of {n_total}")
    st.dataframe(show.rename(columns={"night_orders": "night orders (8 wks)", "breakeven": "break-even / night",
                                      "low": "low / night", "base": "base / night", "high": "high / night"}),
                 hide_index=True)

    st.markdown("**What if the fee waiver ended?** Night orders would fall about 7%, but each order earns more, so break-even drops.")
    st.dataframe(cw.rename(columns={"base_per_store_night_now": "base orders / store / night (now)",
                                    "base_per_store_night_full_fee": "base orders / store / night (full fee)",
                                    "breakeven_now": "break-even (now)", "breakeven_full_fee": "break-even (full fee)"}),
                 hide_index=True)
    st.caption("The waiver adjustment is a rough estimate scaled from the experiment's control group.")


# ---------------- Explorer tab ----------------
XBANDS = ["Night (00-04)", "Morning (04-12)", "Afternoon (12-17)", "Evening (17-22)", "Late (22-24)"]
XGROUPS = ["control", "free_delivery"]
XMETRICS = ["Orders", "GMV (Rs)", "AOV (Rs)", "Margin / order (Rs)", "On-time %"]


def x_metrics(df, by):
    g = df.groupby(by, as_index=False)[["orders", "gmv", "cm", "on_time_orders"]].sum()
    g["Orders"] = g["orders"]
    g["GMV (Rs)"] = g["gmv"]
    g["AOV (Rs)"] = g["gmv"] / g["orders"]
    g["Margin / order (Rs)"] = g["cm"] / g["orders"]
    g["On-time %"] = 100 * g["on_time_orders"] / g["orders"]
    return g.drop(columns=["orders", "gmv", "cm", "on_time_orders"])


def x_repeat(cdf, by=None):
    # share of customers with 2+ orders in the selected slice
    keys = ["customer_id"] + ([by] if by else [])
    per = cdf.groupby(keys, as_index=False)["orders"].sum()
    per["rep"] = (per["orders"] >= 2).astype(int)
    if by:
        return per.groupby(by, as_index=False)["rep"].mean().assign(**{"Repeat %": lambda t: 100 * t["rep"]}).drop(columns="rep")
    return 100 * per["rep"].mean() if len(per) else float("nan")


def render_explorer():
    st.subheader("Explorer: orders, GMV, AOV, margin, repeat rate and on-time %")
    cities = sorted(xdata["city"].unique())
    f1, f2, f3, f4 = st.columns(4)
    s_city = f1.multiselect("City", cities, default=cities)
    s_band = f2.multiselect("Hour band", XBANDS, default=XBANDS)
    w_lo, w_hi = f3.select_slider("Weeks (launch = week 9)", options=list(range(1, 17)), value=(1, 16))
    s_grp = f4.multiselect("Experiment group", XGROUPS, default=XGROUPS)
    if not (s_city and s_band and s_grp):
        st.warning("Pick at least one city, hour band and experiment group.")
        return
    sub = xdata[xdata["city"].isin(s_city) & xdata["hour_band"].isin(s_band)
                & xdata["week"].between(w_lo, w_hi) & xdata["experiment_group"].isin(s_grp)]
    csub = xcust[xcust["city"].isin(s_city) & xcust["hour_band"].isin(s_band)
                 & xcust["week"].between(w_lo, w_hi) & xcust["experiment_group"].isin(s_grp)]
    if sub.empty:
        st.warning("No orders in this slice.")
        return

    tot = x_metrics(sub.assign(k=1), "k").iloc[0]
    m = st.columns(6)
    m[0].metric("Orders", f"{tot['Orders']:,.0f}")
    m[1].metric("GMV", f"Rs {tot['GMV (Rs)']/1e5:,.1f} lakh")
    m[2].metric("AOV", f"Rs {tot['AOV (Rs)']:,.2f}")
    m[3].metric("Margin / order", f"Rs {tot['Margin / order (Rs)']:,.2f}")
    m[4].metric("Repeat rate", f"{x_repeat(csub):.1f}%")
    m[5].metric("On-time", f"{tot['On-time %']:.1f}%")
    st.caption("Margin = 22% of (GMV - discount) + delivery fee - rider cost - Rs 7 packaging. It leaves out the fixed night store cost. "
               "Repeat rate = customers with 2+ orders in the slice, as a share of customers with at least one.")
    if set(s_band) == {XBANDS[0]} and set(s_grp) == set(XGROUPS) and w_hi >= 9:
        post_weeks = w_hi - max(w_lo, 9) + 1
        stores = xdata[xdata["night_enabled"] & xdata["city"].isin(s_city)]["store_id"].nunique()
        net = (tot["Margin / order (Rs)"] * tot["Orders"] - 2300 * 7 * post_weeks * stores) / tot["Orders"]
        st.info(f"After the night store cost (Rs 2,300 per store per night, {stores} stores): **Rs {net:,.2f} per night order**.")

    st.markdown("**Trend by week**")
    t_a, t_b = st.columns(2)
    metric = t_a.selectbox("Metric", XMETRICS, index=3)
    split = t_b.radio("Split by", ["None", "City", "Hour band", "Experiment group"], horizontal=True)
    col = {"None": None, "City": "city", "Hour band": "hour_band", "Experiment group": "experiment_group"}[split]
    by = ["week"] + ([col] if col else [])
    trend = x_metrics(sub, by)
    fig = px.line(trend, x="week", y=metric, color=col, markers=True)
    fig.add_vline(x=8.5, line_dash="dot", annotation_text="launch")
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Drill down: city, then store, then hour**")
    lvl1 = x_metrics(sub, "city").merge(x_repeat(csub, "city"), on="city", how="left")
    st.dataframe(lvl1.round(2), hide_index=True)
    d_city = st.selectbox("Drill into a city", ["(none)"] + s_city)
    if d_city != "(none)":
        cs = sub[sub["city"] == d_city]
        st.dataframe(x_metrics(cs, "store_id").round(2), hide_index=True)
        d_store = st.selectbox("Drill into a store", ["(none)"] + sorted(cs["store_id"].unique()))
        if d_store != "(none)":
            hs = x_metrics(cs[cs["store_id"] == d_store], "hr").rename(columns={"hr": "hour"})
            st.plotly_chart(px.bar(hs, x="hour", y=metric), width="stretch")
            st.dataframe(hs.round(2), hide_index=True)
    st.caption("Repeat rate is shown down to city level only. It cannot be split by store or hour without the customer table at that grain.")


with t6:
    render_explorer()