# Palo Alto Networks — Attrition Risk Dashboard

## Files
- `app.py` — the Streamlit dashboard
- `attrition_data.csv` — the employee dataset (must stay in the same folder as `app.py`)
- `requirements.txt` — Python dependencies

## How to run

1. Install dependencies (ideally in a virtual environment):
   ```
   pip install -r requirements.txt
   ```
2. Make sure `attrition_data.csv` is in the same folder as `app.py`.
3. Launch the dashboard:
   ```
   streamlit run app.py
   ```
4. Your browser will open automatically at `http://localhost:8501`.

## What's inside

- **Attrition Overview** — overall attrition rate, retained vs exited split, department and role ranking
- **Department & Role Heatmap** — attrition intensity matrix across department × job role, top hotspot combinations, headcount vs attrition rate
- **Demographic Explorer** — attrition by age group, gender, marital status, education level/field
- **Tenure & Workload** — attrition by tenure bucket, overtime, business travel frequency, promotion stagnation, distance from home

## Filters (sidebar)

- Department, Job Role, Tenure range (Years at Company), Business Travel, OverTime, Gender

All charts and KPIs update live as filters change.

## Deploying to Streamlit Cloud

Make sure `app.py` and `attrition_data.csv` sit in **the same folder** in your GitHub repo
(e.g. both directly in `HR/`, or both at the repo root — whichever you use, keep them together).
The app locates the CSV relative to its own file location, so this works regardless of
which folder Streamlit Cloud uses as its working directory. If the CSV is still missing at
runtime, the app will show a sidebar file-uploader instead of crashing.

## Notes / next steps

This covers the "Streamlit dashboard" deliverable from the project brief. Two deliverables remain:
- Research paper (EDA + insights + recommendations)
- Executive summary for stakeholders

Happy to build either of those next.
