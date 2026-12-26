import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    o = pd.read_parquet("data/orders.parquet")
    o["band"] = pd.cut(o.hr, [-1, 3, 5, 21, 23], labels=["00-04 night", "04-06", "06-22", "22-24"]).astype(str)
    o["shift"] = o.is_night.map({True: "Night", False: "Day"})
    o["grp"] = o.grp.fillna("unassigned")
    o["cm"] = o.net_rev - o.rider - o.packaging - o.store_cost
    o["on_time"] = o.on_time.astype(float)
    return o

o = load()
st.title("Zippto Night Owl: Night vs Day")
st.caption("Cleaned, delivered orders · IST · Night = 00:00–04:00 · Launch = 28 Sep 2026")
sb = st.sidebar
since = sb.toggle("Since launch only", True)
f = o[o.since_launch] if since else o
for label, col in [("City", "city"), ("Hour band", "band"), ("Week", "week"), ("Experiment group", "grp")]:
    pick = sb.multiselect(label, sorted(f[col].unique()), placeholder="All")
    if pick:
        f = f[f[col].isin(pick)]
refunds = sb.checkbox("Deduct refunds from margin", False)
if refunds:
    f = f.assign(cm=f.cm - f.refund)
if f.empty:
    st.info("No orders match these filters.")
    st.stop()

def kpis(x):
    return {"Orders": f"{len(x):,}", "GMV": f"₹{x.gmv.sum()/1e5:,.1f} L", "AOV": f"₹{x.gmv.mean():,.0f}",
            "Margin / order": f"₹{x.cm.mean():,.2f}",
            "Repeat rate": f"{(x.customer_id.value_counts() >= 2).mean():.1%}", "On-time": f"{x.on_time.mean():.1%}"}

for name, x in [("All selected", f), ("Night", f[f.is_night]), ("Day", f[~f.is_night])]:
    if len(x):
        st.subheader(name)
        for c, (k, v) in zip(st.columns(6), kpis(x).items()):
            c.metric(k, v)

def agg(x, by):
    return x.groupby(by, as_index=False).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                                             margin_per_order=("cm", "mean"), on_time=("on_time", "mean"))

t1, t2, t3 = st.tabs(["Trends", "Drill-down", "Experiment"])
with t1:
    metric = st.selectbox("Metric", ["orders", "gmv", "aov", "margin_per_order", "on_time"])
    st.plotly_chart(px.line(agg(f, ["week", "shift"]), x="week", y=metric, color="shift", markers=True))
    st.plotly_chart(px.bar(agg(f, ["city", "shift"]), x="city", y=metric, color="shift", barmode="group"))
with t2:
    city = st.selectbox("City", sorted(f.city.unique()))
    c = f[f.city == city]
    st.dataframe(agg(c, ["store_id", "shift"]).round(2), hide_index=True)
    store = st.selectbox("Store", sorted(c.store_id.unique()))
    s = c[c.store_id == store]
    st.dataframe(agg(s, ["band"]).round(2), hide_index=True)
    st.caption("Latest 500 orders for this store")
    st.dataframe(s.sort_values("ts_ist", ascending=False).head(500)[
        ["order_id", "ts_ist", "gmv", "discount", "delivery_fee", "refund", "cm", "delivered_minutes"]], hide_index=True)
with t3:
    st.caption("Full experiment since launch. Sidebar filters do not apply to these two tables.")
    st.dataframe(pd.read_csv("docs/experiment.csv").round(4), hide_index=True)
    w = pd.read_csv("docs/novelty_weekly.csv")
    st.plotly_chart(px.line(w, x="week", y=["lift_pct", "ci_low_pct", "ci_high_pct"], markers=True,
                            title="Night-order lift by week (%), 95% CI"))
