# sFMEA + HHE Toolkit

A lightweight **Streamlit application** for supporting safety engineering and regulatory workflows.  
It enables risk evaluation using sFMEA data and generates **Health Hazard Evaluation (HHE)** summaries for reviews, MDR, and CAPA processes.

---

## Features
- Upload sFMEA files (`.csv` or `.xlsx`)
- Auto-calculate **Risk Priority Number (RPN = S × O × D)**
- Risk banding: *Unacceptable* / *ALARP* / *Acceptable*
- Interactive bubble heatmap (Severity vs Occurrence, colored by average Detection)
- Export filtered results to **CSV**
- Generate **HHE PDF reports** for documentation and audits

---

## Standards Context
This tool is aligned with:
- **ISO 14971**: Risk management for medical devices  
- **Post-market surveillance** workflows (HHE, CAPA triggers, MDR reporting)  

---

## Quick Start (Local)

Clone the repo and install dependencies in a virtual environment:

```bash
git clone https://github.com/<your-username>/sfmea-health-hazard-analysis-tool.git
cd sfmea-health-hazard-analysis-tool

python3 -m venv .venv
source .venv/bin/activate   # On Linux/Mac
# .venv\Scripts\activate    # On Windows PowerShell

pip install -r requirements.txt
streamlit run app.py
---

## Template Data
Use the sample file provided:
---

data/sfmea_sample.csv
