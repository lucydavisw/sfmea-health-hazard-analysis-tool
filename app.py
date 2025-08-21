import io
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime

st.set_page_config(page_title="sFMEA + HHE Toolkit", layout="wide")

# --- Helpers ---
def compute_rpn(df):
    for col in ["Severity(S 1-5)","Occurrence(O 1-5)","Detection(D 1-5)"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df["RPN"] = df["Severity(S 1-5)"] * df["Occurrence(O 1-5)"] * df["Detection(D 1-5)"]
    return df

def risk_band(rpn, s):
    # Simple policy: any Severity >=4 with RPN>=30 => Unacceptable; RPN 15-29 => ALARP; else Acceptable
    if s >= 4 and rpn >= 30: return "Unacceptable"
    if rpn >= 15: return "ALARP"
    return "Acceptable"

def plot_heatmap(df):
    # Heatmap S (y) vs O (x); bubble size ~ count; color by average D
    pivot = df.groupby(["Occurrence(O 1-5)","Severity(S 1-5)"]).agg(cnt=("RPN","count"), D=("Detection(D 1-5)","mean")).reset_index()
    fig, ax = plt.subplots(figsize=(6,5))
    sc = ax.scatter(pivot["Occurrence(O 1-5)"], pivot["Severity(S 1-5)"], s=pivot["cnt"]*150, c=pivot["D"], alpha=0.7)
    ax.set_xlabel("Occurrence (O)")
    ax.set_ylabel("Severity (S)")
    ax.set_title("sFMEA Density (bubble=size, color=avg D)")
    ax.set_xticks([1,2,3,4,5]); ax.set_yticks([1,2,3,4,5])
    cbar = plt.colorbar(sc); cbar.set_label("Avg Detection (D)")
    ax.grid(True, linestyle="--", alpha=0.3)
    st.pyplot(fig)

def generate_hhe_pdf(summary, findings_df):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 40
    c.setFont("Helvetica-Bold", 14); c.drawString(40, y, "Health Hazard Evaluation (HHE) Summary"); y -= 20
    c.setFont("Helvetica", 10)
    for line in summary:
        c.drawString(40, y, line); y -= 14
    y -= 8
    c.setFont("Helvetica-Bold", 11); c.drawString(40, y, "Top Findings"); y -= 16
    c.setFont("Helvetica", 9)
    cols = ["Function","Failure_Mode","Effect","Severity(S 1-5)","Occurrence(O 1-5)","Detection(D 1-5)","RPN","Risk_Band","Proposed_Actions","Owner","Due_Date","PostMarket_Link"]
    for _, row in findings_df[cols].head(8).iterrows():
        text = f"- [{row['Risk_Band']}] {row['Function']} / {row['Failure_Mode']} → RPN={row['RPN']} | S={row['Severity(S 1-5)']} O={row['Occurrence(O 1-5)']} D={row['Detection(D 1-5)']} | Action: {row['Proposed_Actions']} | Owner: {row['Owner']} | Due: {row['Due_Date']} | Link: {row['PostMarket_Link']}"
        for chunk in [text[i:i+110] for i in range(0, len(text), 110)]:
            c.drawString(40, y, chunk); y -= 12
            if y < 60:
                c.showPage(); y = h - 40; c.setFont("Helvetica", 9)
    c.showPage(); c.save()
    buf.seek(0)
    return buf

# --- UI ---
st.title("sFMEA + HHE Toolkit")
st.caption("Upload sFMEA data, compute RPN, visualize risk, and generate an HHE PDF. (ISO 14971 aligned)")

uploaded = st.file_uploader("Upload sFMEA file (CSV or XLSX). Or use sample below.", type=["csv","xlsx"])
use_sample = st.checkbox("Use sample data", value=True if not uploaded else False)

if uploaded:
    if uploaded.name.lower().endswith(".csv"):
        df = pd.read_csv(uploaded)
    else:
        df = pd.read_excel(uploaded)
elif use_sample:
    df = pd.read_csv("data/sfmea_sample.csv")
else:
    st.stop()

required_cols = ["Function","Failure_Mode","Effect","Cause",
                 "Severity(S 1-5)","Occurrence(O 1-5)","Detection(D 1-5)",
                 "Current_Controls","Detectability_Method","Proposed_Actions",
                 "Owner","Due_Date","Status","PostMarket_Link"]
missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing columns: {missing}")
    st.stop()

df = compute_rpn(df)
df["Risk_Band"] = [risk_band(r, s) for r, s in zip(df["RPN"], df["Severity(S 1-5)"])]

# Filters / thresholds
col1, col2, col3 = st.columns(3)
with col1:
    rpn_cut = st.slider("RPN threshold for review", 10, 125, 30, 5)
with col2:
    show_only = st.selectbox("Show", ["All","Unacceptable","ALARP","Acceptable"], index=1)
with col3:
    export_name = st.text_input("Export base filename", "hhe_summary")

filtered = df.copy()
if show_only != "All":
    filtered = filtered[filtered["Risk_Band"] == show_only]
filtered = filtered.sort_values(["Risk_Band","RPN"], ascending=[True, False])

st.subheader("Risk Heatmap")
plot_heatmap(df)

st.subheader("Findings")
st.dataframe(filtered, use_container_width=True)

# HHE Summary text (very brief, portfolio-ready)
u_cnt = (df["Risk_Band"] == "Unacceptable").sum()
a_cnt = (df["Risk_Band"] == "ALARP").sum()
acc_cnt = (df["Risk_Band"] == "Acceptable").sum()
summary_lines = [
    f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
    f"Items by band → Unacceptable: {u_cnt} | ALARP: {a_cnt} | Acceptable: {acc_cnt}",
    f"Policy: S>=4 & RPN>=30 => Unacceptable; 15<=RPN<30 => ALARP; else Acceptable.",
    "Recommendations: For Unacceptable risks, raise CAPA, perform sFMEA update, consider MDR assessment.",
]

# Downloads
st.subheader("Export")
csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button("Download filtered CSV", data=csv_bytes, file_name=f"{export_name}.csv", mime="text/csv")

pdf_buf = generate_hhe_pdf(summary_lines, filtered)
st.download_button("Download HHE PDF", data=pdf_buf, file_name=f"{export_name}.pdf", mime="application/pdf")

st.success("Analysis ready. Attach the CSV/PDF in MDR/business review packets or link CAPA IDs.")
