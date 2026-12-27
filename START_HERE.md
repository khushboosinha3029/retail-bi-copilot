# Start here, Khushboo

## What you have

A fully working first-version GitHub portfolio project, with public retail data, SQL queries, a Streamlit dashboard, a forecast, a natural-language analytics assistant and automated tests.

## First session: run the application

1. Extract the ZIP.
2. Open Terminal on your Mac and navigate into the extracted `retail-bi-copilot` folder.
3. If Python 3.12 is installed, run the following one line at a time.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Your browser should open a local Streamlit URL. If it doesn't, copy the local URL shown in Terminal. Stop the server with Ctrl+C when done.

## Second session: learn what it does

- Start in Overview; change the date and geography filters.
- Try Products & markets. Explain why stock-code sales are not the same as profit.
- Try Customers; compare recency and repeat-purchase behavior.
- Try Forecast; inspect the validation errors and held-out predictions.
- Ask "What is the return rate?" in Ask Copilot; expand the source query.
- Read Data & methodology; compare the input and excluded line counts.
- Read docs/INTERVIEW_GUIDE.md and complete its practice tasks.

## Third session: put it on your GitHub

Review the code and update the README in your own words. Create a repository named `retail-bi-copilot` (private first if you want to review it). Upload the extracted contents, including the hidden .github and .streamlit folders; do not upload your .venv, API keys or credentials. You can deploy app.py from the repository on Streamlit Community Cloud after you approve the public repository and any deployment settings.

No API key is required. The optional external LLM feature needs a separate API account and configuration; it is not necessary for the core project.

This project was prepared with AI assistance. Before using it in an interview, run it yourself, personalize the analyses, and understand the choices. Never claim you independently wrote code you haven't reviewed.
