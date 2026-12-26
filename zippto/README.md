# Zippto Night Owl
Night vs Day profitability analysis and Streamlit dashboard.

- Live dashboard: ADD_LINK_AFTER_DEPLOY
- Report: docs/REPORT.pdf · CFO memo: docs/CFO_MEMO.pdf · Answers with queries: docs/ANSWERS.md

## Run the dashboard
    pip install -r requirements.txt
    streamlit run app.py
## Rebuild the numbers
Put the dataset CSVs and cost_sheet.json in raw/, then:

    pip install -r requirements.txt -r requirements-analysis.txt
    python analysis.py && python make_docs.py
