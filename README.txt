CEZAR CAR RENTAL — INTERACTIVE PAYMENT DASHBOARD

FILES
- app.py: Streamlit dashboard application
- data 2024(1).xlsx: converted 2024 source workbook
- data2025(1).xlsx: converted 2025 source workbook
- requirements.txt: Python dependencies

RUN ON A COMPUTER
1. Install Python 3.10 or newer.
2. Extract this ZIP folder.
3. Open a terminal/command prompt in the extracted folder.
4. Run: pip install -r requirements.txt
5. Run: streamlit run app.py
6. Streamlit opens the interactive dashboard in your browser.

FEATURES
- Filters for year, season, car category, customer history, and payment status
- Executive KPIs and 2024–2025 comparison
- Customer, car category, season, and rental-duration analysis
- Summary of the four predictive models
- Searchable agreement table and CSV export

DATA NOTES
- The dashboard reads the rental agreement list sheet from each workbook.
- LBP monetary values are converted to USD at 89,500 LBP/USD.
- The 2025 agreement with a missing customer name is excluded.
- Rental days are recalculated from In minus Out when both dates are present.
- Outstanding is defined as Balance > $1.
- Exposure is the sum of positive balances; overpayments are not netted against unpaid agreements.
- Customer Type is inferred from business-related terms in the customer name and is only a proxy.
- The four model summaries are fixed report findings; dashboard filters do not retrain the models.
