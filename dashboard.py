"""Run with: streamlit run dashboard.py"""
import pandas as pd
import streamlit as st

from cricket_agent import db
from cricket_agent.cluster import tier

st.set_page_config(page_title="Cricket pain points", layout="wide")
st.title("Cricket pain points")

df = pd.read_sql("""SELECT c.*, k.label, r.author_hash, r.source, r.url FROM complaints c
    JOIN clusters k ON k.id = c.cluster_id JOIN records r ON r.id = c.record_id""", db.connect())
if df.empty:
    st.info("No ranked complaints yet. Run the collect, extract and cluster commands first.")
    st.stop()

for box, column, name in zip(st.columns(4), ["region", "user_role", "category", "source"],
                             ["Region", "Role", "Category", "Source"]):
    if chosen := box.multiselect(name, sorted(df[column].unique())):
        df = df[df[column].isin(chosen)]

if st.toggle("Only problems a product could solve"):
    df = df[df.product_solvable == 1]

table = df.groupby("label").agg(Instances=("author_hash", "nunique"),
                                Severity=("severity_score", "mean"),
                                Workaround=("workaround_effort", "mean"))
table = table.sort_values(["Instances", "Severity"], ascending=False)
table.insert(0, "Tier", [tier(n) for n in table.Instances])
st.dataframe(table.round(1), width="stretch")

if len(table):
    label = st.selectbox("Read the quotes for", table.index)
    st.dataframe(df[df.label == label][["exact_quote", "existing_workaround", "severity_score",
                                        "region", "user_role", "url"]],
                 hide_index=True, width="stretch", column_config={"url": st.column_config.LinkColumn()})
