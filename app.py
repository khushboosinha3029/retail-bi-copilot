"""Streamlit entry point for the Retail Intelligence Copilot."""
from pathlib import Path
import json, os
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from copilot.data import ROOT, demo_data, clean, connect
from copilot.analytics import Scope, kpis, trend, leaderboard, customers, weekly
from copilot.forecast import evaluate
from copilot.assistant import answer, SUGGESTIONS

st.set_page_config(page_title="Retail Intelligence Copilot",page_icon="📊",layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1420px; padding-top: 2.1rem; padding-bottom: 3rem;}
[data-testid="stMetric"] {background: #ffffff; border: 1px solid #dce3eb; padding: 16px 18px; border-radius: 12px; box-shadow: 0 3px 8px #2a426910;}
[data-testid="stMetricLabel"] {font-size: .88rem; color:#49627d;}
[data-testid="stMetricValue"] {font-weight: 650; color:#183951;}
[data-testid="stSidebar"] {border-right: 1px solid #dce3eb;}
h1,h2,h3 {letter-spacing:-0.025em;}
</style>""",unsafe_allow_html=True)

DATA=ROOT/"data"/"online_retail_clean.csv.gz"
AUDIT=ROOT/"data"/"audit.json"

@st.cache_data(show_spinner="Loading transactions…")
def load(source):
    if source=="UCI Online Retail" and DATA.exists() and AUDIT.exists():
        frame=pd.read_csv(DATA,dtype={"customer":"string","invoice":"string","sku":"string","day":"string"})
        return frame,json.loads(AUDIT.read_text())
    return clean(demo_data())

def money(v):
    return "—" if v is None else f"£{v:,.0f}"
def number(v):
    return f"{int(v):,}"
def share(v):
    return "—" if v is None else f"{v:.1%}"
def plot_style(fig,height=340):
    fig.update_layout(height=height,margin=dict(l=10,r=10,t=20,b=10),paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",font=dict(color="#31475e"),legend=dict(orientation="h",y=1.15))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#e4eaf1",zerolinecolor="#dce3eb")
    return fig

with st.sidebar:
    st.title("Retail Intelligence")
    st.caption("Khushboo Sinha · MSBA portfolio project")
    source=st.selectbox("Dataset",["UCI Online Retail","Synthetic demo"] if DATA.exists() and AUDIT.exists() else ["Synthetic demo"])
    frame,audit=load(source)
    lo,hi=pd.Timestamp(frame.day.min()).date(),pd.Timestamp(frame.day.max()).date()
    dates=st.date_input("Transaction period",value=(lo,hi),min_value=lo,max_value=hi,key=f"dates-{source}")
    country=st.selectbox("Customer country",["All countries"]+sorted(frame.country.unique().tolist()),key=f"country-{source}")
    page=st.radio("Workspace",["Overview","Products & markets","Customers","Forecast","Ask Copilot","Data & methodology"],label_visibility="visible")
    st.divider()
    st.caption("Currency: GBP • Date filters are inclusive")
    if source=="UCI Online Retail":
        st.caption("Historical dataset: December 2010–December 2011")
        st.link_button("UCI source & attribution","https://archive.ics.uci.edu/dataset/352/online-retail")
    else:
        st.warning("Fictional data. Not evidence of real business outcomes.")

if len(dates)!=2:
    st.info("Choose both a start and end date.")
    st.stop()
scope=Scope(str(dates[0]),str(dates[1]),country)
# Connection is recreated for each run rather than shared across concurrent users.
# Cache decoded data via st.cache_data and retain a read-only connection per session.
if st.session_state.get("db_source")!=source:
    if "db" in st.session_state:
        st.session_state["db"].close()
    st.session_state["db"]=connect(frame)
    st.session_state["db_source"]=source
db=st.session_state["db"]
k,ksql=kpis(db,scope)
st.title({"Overview":"Executive overview","Products & markets":"Products & markets","Customers":"Customer insights",
          "Forecast":"Sales forecast","Ask Copilot":"Ask Copilot","Data & methodology":"Data & methodology"}[page])
st.caption(f"{source}  ·  {scope.label}  ·  {number(k['lines'])} filtered transaction lines")
if not k["lines"]:
    st.warning("No transactions match these filters. Choose a broader period or another geography.")
if page=="Overview":
    cols=st.columns(4)
    cols[0].metric("Net sales",money(k["net_sales"]))
    cols[1].metric("Purchase invoices",number(k["orders"]))
    cols[2].metric("Average purchase invoice",money(k["aov"]))
    cols[3].metric("Identified buyers",number(k["known_customers"]))
    st.markdown("### Sales over time")
    t,_=trend(db,scope)
    fig=px.area(t,x="month",y="net_sales",color_discrete_sequence=["#217a91"],labels={"month":"Month","net_sales":"Net sales (£)"})
    fig.update_traces(line=dict(width=2.8),fillcolor="rgba(33,122,145,0.16)")
    fig.update_yaxes(tickprefix="£")
    st.plotly_chart(plot_style(fig),width="stretch")
    left,right=st.columns([1.05,1])
    with left:
        st.markdown("### Sales breakdown")
        b=st.columns(3)
        b[0].metric("Gross sales",money(k["gross_sales"]))
        b[1].metric("Return value",money(k["returns"]))
        b[2].metric("Return / gross",share(k["return_rate"]))
        st.caption("Transaction-period value ratio, not a purchase-cohort return probability.")
    with right:
        st.markdown("### Top markets")
        f,_=leaderboard(db,scope,"country")
        if len(f):
            fig=px.bar(f.head(5).sort_values("net_sales"),x="net_sales",y="item",orientation="h",
                labels={"net_sales":"Net sales (£)","item":""},color_discrete_sequence=["#326b99"])
            fig.update_xaxes(tickprefix="£")
            st.plotly_chart(plot_style(fig,245),width="stretch")
    with st.expander("Metric definitions and evidence"):
        st.write("Net sales = gross positive transaction value minus negative transaction value. Sales are recorded transaction values, not audited revenue or profit. Average purchase invoice = gross sales / purchase invoices. Return-only invoices are excluded from order counts.")
        st.code(ksql,language="sql")
        st.write("Bound parameters:",scope.params)
    st.download_button("Download KPI summary",pd.DataFrame([k]).to_csv(index=False),"retail_kpis.csv","text/csv")

elif page=="Products & markets":
    a,b=st.columns(2)
    with a:
        st.subheader("Top merchandise-like codes")
        f,sql=leaderboard(db,scope,"sku")
        if len(f):
            p=f.copy();p["label"]=p["description"].str.slice(0,36)+" ("+p["item"]+")"
            fig=px.bar(p.sort_values("net_sales"),x="net_sales",y="label",orientation="h",
                color_discrete_sequence=["#217a91"],labels={"net_sales":"Net sales (£)","label":""})
            fig.update_xaxes(tickprefix="£")
            st.plotly_chart(plot_style(fig,410),width="stretch")
            st.dataframe(f,hide_index=True,width="stretch")
        st.caption("Product rankings include codes starting with five digits (or synthetic P01-style codes). This heuristic excludes common postage/service codes; verify product master data. All valid lines still count in sales KPIs.")
        with st.expander("SQL evidence"):
            st.code(sql,language="sql")
    with b:
        st.subheader("Top countries by net sales")
        f2,sql2=leaderboard(db,scope,"country")
        if len(f2):
            fig=px.bar(f2.sort_values("net_sales"),x="net_sales",y="item",orientation="h",
                color_discrete_sequence=["#326b99"],labels={"net_sales":"Net sales (£)","item":""})
            fig.update_xaxes(tickprefix="£")
            st.plotly_chart(plot_style(fig,410),width="stretch")
            st.dataframe(f2,hide_index=True,width="stretch")
        with st.expander("SQL evidence"):
            st.code(sql2,language="sql")
    st.download_button("Export stock-code leaderboard",f.to_csv(index=False),"stock_code_leaderboard.csv","text/csv")
    st.info("Business use: prioritize the highest-value stock codes and markets for investigation. Use cost, margins, fulfillment and inventory records before making promotion or purchasing decisions.")

elif page=="Customers":
    f,sql=customers(db,scope)
    if f.empty:
        st.info("There are no identified purchasing customers in this scope.")
    else:
        groups=f.groupby("segment",as_index=False).agg(buyers=("customer","count"),net_sales=("net_sales","sum"))
        repeat=(f.orders>=2).mean()
        cols=st.columns(3)
        cols[0].metric("Identified buyers",number(len(f)))
        cols[1].metric("Repeat buyers (2+ invoices)",share(repeat))
        cols[2].metric("Median recency",f"{f.recency_days.median():.0f} days")
        a,b=st.columns([1,1])
        with a:
            st.subheader("Behavior-based segments")
            fig=px.bar(groups.sort_values("buyers"),x="buyers",y="segment",orientation="h",
                labels={"buyers":"Identified buyers","segment":""},color_discrete_sequence=["#326b99"])
            st.plotly_chart(plot_style(fig,350),width="stretch")
        with b:
            st.subheader("Segment performance")
            st.dataframe(groups,hide_index=True,width="stretch")
            st.markdown("**Suggested next steps**")
            st.write("Test a reactivation campaign for buyers inactive more than 90 days; consider loyalty offers for active repeat buyers. Use a randomized experiment to measure incremental impact.")
            st.caption("Segments are rule-based descriptions, not churn predictions. Unknown customer IDs are excluded.")
            st.download_button("Export segment summary",groups.to_csv(index=False),"customer_segments.csv","text/csv")
    with st.expander("SQL evidence and segment rules"):
        st.code(sql,language="sql")
        st.write("Recency = days since most recent positive purchase within scope, evaluated at the selected end date. Frequency = number of distinct purchase invoices. Inactive >90 days takes priority; active buyers are split into one, two or 3+ purchase invoices.")

elif page=="Forecast":
    st.subheader("Four-week net sales outlook")
    w,sql=weekly(db,scope)
    try:
        f=evaluate(w)
    except ValueError as err:
        st.warning(str(err))
    else:
        cols=st.columns(3)
        cols[0].metric("Next 4 weeks · point forecast",money(f["future"].sum()))
        cols[1].metric("Holdout MAE / week",money(f["holdout_mae"]))
        cols[2].metric("Model selected",f["model"])
        chart=go.Figure()
        chart.add_scatter(x=w.index,y=w.values,name="Actual net sales",mode="lines",line=dict(color="#326b99",width=2.4))
        future=f["future"]
        chart.add_scatter(x=[w.index[-1],*future.index],y=[w.iloc[-1],*future.values],name="Point forecast",mode="lines+markers",line=dict(color="#d17c32",dash="dash",width=2.8))
        chart.update_yaxes(tickprefix="£")
        chart.update_xaxes(title="Week ending Sunday")
        st.plotly_chart(plot_style(chart,420),width="stretch")
        a,b=st.columns(2)
        with a:
            st.subheader("Validation model comparison")
            scores=pd.DataFrame({"Model":f["validation_mae"].keys(),"Validation MAE (£)":f["validation_mae"].values()}).sort_values("Validation MAE (£)")
            st.dataframe(scores,hide_index=True,width="stretch")
        with b:
            st.subheader("Unseen holdout: last four weeks")
            h=pd.concat([f["holdout_actual"],f["holdout_predicted"]],axis=1)
            st.dataframe(h, width="stretch")
            st.caption(f"Last-week baseline holdout MAE: {money(f['baseline_holdout_mae'])}.")
        st.download_button("Download four-week forecast",future.to_csv(),"weekly_forecast.csv","text/csv")
        st.warning("Historical analytics exercise. The model uses only complete Monday–Sunday weeks; missing days are treated as zero sales. It does not model promotions, seasonality beyond recent history, stock-outs or prediction intervals. The forecast is not current demand.")
    with st.expander("Forecasting methodology"):
        st.write("Three candidates are compared by mean absolute error over three sequential four-week validation folds. The winning method is measured on the final untouched four-week holdout, then refit using all complete weeks. At least 28 complete weeks are required.")
        st.code(sql,language="sql")

elif page=="Ask Copilot":
    st.subheader("Ask a business question")
    st.caption("Answers are computed from fixed SQL queries and the selected dashboard scope. The offline language router matches six supported analytical intents.")
    with st.form("question_form"):
        q=st.text_input("Question",value="Summarize sales performance",max_chars=300,placeholder="What is the return rate?")
        enable=bool(os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENAI_MODEL"))
        use_llm=st.checkbox("Use optional OpenAI intent router (sends only your question to the API; may incur charges)",disabled=not enable)
        submit=st.form_submit_button("Ask Copilot",type="primary")
    st.caption("Try: "+" · ".join(SUGGESTIONS))
    if submit:
        r=answer(db,scope,q,use_llm)
        st.markdown("### Answer")
        st.write(r["answer"])
        st.caption(r["scope"]+" • "+r["method"])
        if r["table"] is not None:
            st.dataframe(r["table"],hide_index=True,width="stretch")
        if r["sql"]:
            with st.expander("Verify the source query"):
                st.code(r["sql"],language="sql")
                st.write("Bound parameters:",r["parameters"])
                st.caption("The SQL is fixed and parameterized; the router never writes SQL.")
    if not enable:
        st.info("Offline mode is fully functional without an API key. An optional LLM router can be enabled locally; see README.")

else:
    st.subheader("Data provenance")
    if source=="UCI Online Retail":
        st.markdown("Chen, D. (2015). [Online Retail](https://doi.org/10.24432/C5BW33) [Dataset]. UCI Machine Learning Repository. CC BY 4.0.")
        st.write("Historical transactions of a UK online retailer. Cleaned data is bundled with the project; data transformations are documented and reproducible.")
    else:
        st.write("Seeded synthetic transactions for a fictional retailer, generated locally. Do not treat results as real.")
    c=st.columns(4)
    c[0].metric("Input lines",number(audit["input_rows"]))
    c[1].metric("Kept lines",number(audit["kept_rows"]))
    c[2].metric("Excluded lines",number(audit["excluded_rows"]))
    c[3].metric("Unknown customer lines",number(audit["unknown_customer_rows"]))
    st.json(audit)
    st.write("Cleaning: parse timestamps and numeric fields; exclude missing required identifiers/country/date, nonpositive unit price, zero quantity and inconsistent positive cancellation quantities. Retain negative quantities as booked returns; keep identical rows because no row identifier proves duplication. Compute line values in integer pence.")
    st.write("Limitations: no gross margin, marketing spend, inventory on hand, causal treatment assignments, or current data. Country indicates customer residence, not shipping location. Customer segment analysis excludes records without customer ID.")
    st.download_button("Export data quality audit",json.dumps(audit,indent=2),"data_audit.json","application/json")

st.divider()
st.caption("Retail Intelligence Copilot · Portfolio project for Khushboo Sinha · for analytical demonstration, not financial guidance")
