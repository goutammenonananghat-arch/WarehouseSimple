# Warehouse Optimizer — beginner version
Install: python -m pip install -r requirements.txt
Run: python -m streamlit run app.py
Close Excel before saving from the dashboard. Apply changes writes inputs and results to master_data.xlsx. Reopening the app loads saved values.
The optimizer tries every feasible capacity block and keeps the cheapest. The model uses the professor's case-specific stored fraction (1 - monthly turnover). Very small blocks or very large demand increase the number of iterations.
