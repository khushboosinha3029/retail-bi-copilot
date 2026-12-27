# Retail Intelligence Copilot

**[Launch the live interactive demo](https://khushboo-retail-bi-copilot.streamlit.app/)** — no installation or API key required.

**A business analytics and AI-assisted decision-support portfolio project for Khushboo Sinha**  
MS Business Analytics · UC Irvine, Paul Merage School of Business

Retail managers need a clear picture of sales, returns, customer behavior and near-term demand. This application turns historical retail transaction lines into a reproducible SQL dashboard and a constrained natural-language analytics assistant.

## Results at a glance

The default dataset is **UCI Online Retail**, covering December 1, 2010 – December 9, 2011. These results are from the cleaned public dataset, not contemporary business performance or a simulated company.

| Metric | Full dataset, all countries |
|---|---:|
| Input transaction lines | 541,909 |
| Valid lines retained | 539,392 |
| Net recorded transaction value | £9,769,872.05 |
| Gross positive transaction value | £10,666,684.54 |
| Negative transaction value (returns) | £896,812.49 |
| Purchase invoices | 19,960 |
| Identified purchasing customers | 4,338 |
| Repeat buyers within period | 65.6% |
| Holdout MAE, selected forecast | £35,786 per week |
| Holdout MAE, last-week baseline | £50,490 per week |

The 12-week linear trend achieved roughly 29% lower mean absolute error than the last-week forecast on one held-out four-week period. This is an **historical exercise, not evidence of future accuracy** or real commercial impact.

### Business questions supported

- How much transaction value was generated, after returns?
- Which merchandise-like stock codes and customer countries contributed the most net sales?
- Which identified customers bought repeatedly or have been inactive for over 90 days?
- What is a plausible four-week sales outlook, and how well does the chosen forecasting approach perform on unseen data?
- Can a manager ask these questions without manually writing SQL?

## Run locally (no API key or network needed after installation)

Requires Python 3.12 recommended.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL shown by Streamlit (usually http://localhost:8501). The cleaned public dataset is included. Select a transaction period and an optional customer country on the left; choose a workspace to explore.

A synthetic demo dataset is also available; it is generated locally and labeled fictional.

## App features

| Workspace | What it does |
|---|---|
| Overview | Filtered KPIs, monthly net sales, returns and country rankings, CSV export |
| Products & markets | Top 10 merchandise-like stock codes and country leaderboards; SQL evidence |
| Customers | Recency and observed repeat purchase segmentation; export aggregated segments |
| Forecast | Four-week historical forecast, chronological validation, held-out test comparison |
| Ask Copilot | Natural-language retrieval to six allowlisted analytics intents; evidence query + parameters |
| Data & methodology | Source provenance, data-quality audit, metric definitions and limitations |

## Architecture

```mermaid
flowchart TD
  A[UCI Online Retail workbook] --> B[Python and Pandas: validation and cleaning]
  B --> C[Compressed cleaned data and audit]
  C --> D[Read-only SQLite database]
  D --> E[Parameterized SQL metrics and segments]
  E --> F[Streamlit dashboard and Plotly charts]
  D --> G[Complete weekly net sales]
  G --> H[Chronological model validation and holdout]
  H --> F
  I[Manager question] --> J[Local TF-IDF intent routing]
  J --> K[Allowlisted analytics function]
  K --> E
  K --> H
  E --> L[Computed answer and SQL evidence]
  H --> L
  L --> F
```

### Explainable analytics

- `copilot/data.py`: transforms the source into invoice, SKU, customer, country, day and line-value columns. Prices are GBP; line values are rounded to integer pence. Positive transaction lines are gross sales; negative lines are booked returns. Invalid input rows are logged in the audit. No costs are available, so figures must not be described as profit.
- `copilot/analytics.py`: SQLite aggregations with bound parameters for date and country; DISTINCT invoice counts prevent double-counting multi-line purchases. Merchandise ranking uses stock codes starting with five digits (or P01-style synthetic codes) to exclude common service codes, a heuristic not a verified product taxonomy.
- `copilot/forecast.py`: builds complete Monday–Sunday weekly series, filling absent days with zero. Compares last-week, recursive 4-week moving average and a 12-week least-squares linear trend. The three four-week validation folds precede the final four-week holdout; the lowest validation MAE selects the model. One forecast is generated on the unseen holdout; the selected model is then refit to all complete weeks for a new four-week outlook. At least 28 complete weeks required.
- `copilot/assistant.py`: TF-IDF and cosine similarity retrieve the closest supported example and route to a prewritten analytics function. Fixed code calculates and formats answers; neither the offline router nor optional LLM can execute arbitrary SQL. Unrecognized, unsupported and ambiguous requests may be declined. Scope is explicitly displayed.

## Optional generative AI integration

The default application **does not require an LLM**. It uses a local NLP retrieval system. If you want to experiment with OpenAI's Responses API, install the optional package:

```bash
python -m pip install -r requirements-llm.txt
# macOS/Linux; replace placeholders locally
export OPENAI_API_KEY="YOUR_API_KEY"
export OPENAI_MODEL="YOUR_AVAILABLE_MODEL"
python -m streamlit run app.py
```

Use the checkbox on Ask Copilot to opt in. Only the typed question and generic routing instructions are sent to the API, not the dataset, computed results, or filtered records. Never enter confidential details in the question. The API may incur separate usage charges. Keep the key out of Git and screenshots. The optional model outputs a fixed label, not the numerical business answer; invalid labels are rejected, and connection failures fall back to local routing. Live API access was not exercised in the development environment; the response-validation path is unit-tested with a mock.

Official API guide: https://developers.openai.com/api/docs/quickstart

## Data provenance and reproducibility

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33.  
Source page: https://archive.ics.uci.edu/dataset/352/online-retail  
Dataset license: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

This repository redistributes a **transformed** version of the public dataset as `data/online_retail_clean.csv.gz`. The original source is not bundled. The source and processed file SHA-256 checksums are in `data/audit.json`.

To reproduce the data:

```bash
python prepare_data.py
# Or if you downloaded the workbook yourself:
python prepare_data.py --source "/path/to/Online Retail.xlsx"
```

This downloads the official ZIP or reads your source, parses and cleans it, produces the compressed file and writes the audit. A fresh run with different library versions may not produce an identical compressed archive; compare the cleaning counts and analytical results.

## Test

```bash
python -m unittest discover -s tests -v
```

Tests cover accounting identities, date and country filters, missing identifiers, customer rules, complete weeks, forecast chronology, dataset checksum, unsupported questions, LLM output allowlisting and application interaction. GitHub Actions runs tests on pushes and pull requests.

## Repository structure

```
retail-bi-copilot/
├── app.py
├── prepare_data.py
├── requirements.txt
├── requirements-llm.txt
├── copilot/
│   ├── data.py
│   ├── analytics.py
│   ├── forecast.py
│   └── assistant.py
├── data/
│   ├── online_retail_clean.csv.gz
│   ├── audit.json
│   └── ATTRIBUTION.md
├── tests/
│   ├── test_core.py
│   └── test_app.py
├── docs/
│   └── INTERVIEW_GUIDE.md
└── .github/workflows/tests.yml
```

## Commercial recommendations and next steps

1. **Market prioritization:** UK customers account for most recorded net transaction value; validate geographic concentration risk and shipping economics before expanding.
2. **Merchandise:** inspect the highest-value stock codes, then combine with cost, availability and returns before placing purchase orders.
3. **Customer retention:** target defined repeat and inactive segments with controlled experiments; assess incremental sales, not just response rates.
4. **Planning:** compare forecast errors against simple baselines and update the model with current data before using it for inventory decisions.

## Limitations

- Historical dataset, not live data. The final partial week is excluded from forecasting; the first forecast week can overlap days of that partial week, but actual partial-week values are not used.
- Returns can relate to earlier purchases; the value ratio is not a cohort return rate. Some valid lines may represent fees or adjustments rather than merchandise.
- Customer ID is missing on many rows. Repeat buying is computed only for identified purchasers within the filtered period, not lifetime retention or causal churn.
- Identical lines are retained because the source has no line-level unique key to establish duplication.
- No marketing spend, costs, inventory or experimental labels. The app does not estimate profit, causal campaign lift or stock-outs.
- NLP handles six supported analytical intents, not general-purpose question answering; semantic routing can be mistaken, so inspect the displayed scope and SQL.
- One test period is insufficient to establish future accuracy. No calibrated prediction interval is supplied.

## About the portfolio

This project was prepared collaboratively with AI assistance for Khushboo Sinha's learning and portfolio review. Before publishing, review the implementation, run the tests, and personalize the conclusions based on your own interpretation. The dataset is public research data; no Dalore or other confidential company records are used.
