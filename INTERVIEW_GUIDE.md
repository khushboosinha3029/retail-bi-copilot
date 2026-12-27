# Khushboo's interview and learning guide
## Retail Intelligence Copilot

### 1. What problem am I solving?

A retail manager often has thousands of records across products, markets, customers and dates. They need answers quickly without having to write SQL for every question. This tool connects an interactive dashboard, an explainable forecasting model, and a narrow natural-language analytics assistant.

Connect it to Dalore: your experience with inventory, sourcing, merchandising and customer decisions gives you a reason to care about a retailer's sales data. This project uses **public UCI data**, not Dalore records. Do not claim business improvements you have not measured.

### 2. Learn the architecture in six steps

1. **Data ingestion:** open `prepare_data.py` and `copilot/data.py`. The workbook contains invoice lines. Each invoice can have several products. Pandas parses dates, quantities and prices, filters invalid lines, and computes line transaction value.
2. **SQL:** open `copilot/analytics.py`. SQLite stores the clean lines. `WHERE day BETWEEN ? AND ?` applies date filters. `SUM(net_pence)/100` calculates GBP net sales. The question mark placeholders are passed actual values separately, improving safety.
3. **Business statistics:** average purchase invoice value is gross positive transaction value divided by the number of distinct purchasing invoices. Return-value ratio equals negative transaction value magnitude divided by gross positive value. A row is not the same as an order.
4. **Customer behavior:** group valid transactions by customer ID. Count distinct purchase invoices; recency is days since the most recent positive purchase. Do not include unknown customers in customer-level frequency. Inactive means more than 90 days since last purchase at the selected end date; it does not prove churn.
5. **Forecast:** in `copilot/forecast.py`, use net sales by complete weeks, compare three methods on ordered validation periods, reserve the last four weeks as a test set, and compute MAE. Do not shuffle time-series observations.
6. **AI assistant:** in `copilot/assistant.py`, TF-IDF converts question text and sample intents into feature vectors. Cosine similarity compares their direction. A high-enough unambiguous match picks one fixed SQL or forecasting operation. Values come from data, not the language model. An optional LLM may classify labels, but the app still uses fixed code to calculate answers.

### 3. Explain your actual findings

- There were 541,909 input transaction lines, of which 539,392 passed cleaning.
- Full-period net recorded transaction value was £9.77M from 19,960 purchase invoices, after subtracting approximately £0.90M of negative transaction value.
- The UK had about £8.21M in net transaction value, or roughly 84% of the total. That signals market concentration, not necessarily profit concentration.
- There were 4,338 identifiable purchasing customers. 65.6% made two or more purchase invoices in the observed period; this is not a lifetime retention rate.
- A 12-week trend had about £35.8k per week MAE on the four-week holdout versus £50.5k from the last-week baseline. The comparison is a single historical evaluation; a future business would need to revalidate it.

### 4. Questions you may be asked

**Why use net and gross transaction value?** Gross reflects positive purchases; negative quantities reflect booked returns or cancellations. Net better describes recorded value after negative lines. Without reliable cost data I cannot calculate the profit.

**Why SQL instead of Python for everything?** SQL is convenient for filtering, aggregating, and counting distinct invoices. Python handles data validation, natural language retrieval, forecasting, and app integration. Each layer has a separate purpose.

**Why not let an LLM generate SQL directly?** The app only supports a small set of fixed business questions. Keeping SQL predefined reduces risks of invalid queries, fabricated values, and unauthorized modification. The user can see the query and filters.

**What is TF-IDF?** Term frequency reflects how often a word appears in a text; inverse document frequency gives less weight to words occurring across many examples. A question can be represented as a weighted vector. The assistant compares it with known examples.

**What is cosine similarity?** A measure of how similar the direction of two vectors is. It is not a probability or calibrated confidence score.

**Why use chronological validation?** Forecasting is about future values. If future observations are mixed into training, the model can leak information from the future. I selected a model on validation, then used the reserved test period once.

**What did you learn from the forecast?** Comparing a sophisticated-sounding method with a simple baseline is important. A basic trend did better on one holdout, but we have limited data and cannot guarantee future performance.

**Is this generative AI?** The default working app uses local NLP retrieval, not an LLM. An optional OpenAI intent router is implemented and mocked in testing, but requires a separate API key/model and has not been live-tested. In either case, the factual answer is generated from SQL and forecast code.

**What would you do next?** Integrate new sales and inventory data; add cost and ad spend; build a richer validated time-series model, uncertainty intervals, monitored data quality and, if appropriate, controlled campaign experiments.

### 5. Practice tasks before you publish

- Run the application locally and review the Data & methodology workspace.
- Change the date filter and predict how KPIs will move before looking at the results.
- Filter to a single country and use Ask Copilot to confirm the dashboard's numbers.
- Write a new SQL query yourself for average invoice value. Compare it to the app.
- Add one new natural-language example to a supported intent; rerun the tests.
- Experiment with the recency cutoff; explain which segments change and why.
- Re-run the forecast on a different, sufficiently long time period; compare holdout MAE.
- Add a paragraph in your own words about a merchandising decision you would investigate, and what missing data you need.
- Review the AI assistance disclosure and only claim the work you can personally explain.

### 6. Resume bullet (draft after review and practice)

- Built and validated a Python/SQL retail analytics portfolio application using 541K public transaction lines, with Streamlit dashboards, customer segmentation, chronological revenue forecasting and evidence-backed natural-language query routing.

Optional second bullet (if you have reproduced and can defend the result):

- Compared three baseline sales-forecasting approaches using rolling chronological validation and a held-out test; achieved approximately 29% lower weekly MAE versus a last-week baseline on one historical four-week holdout.

Do not imply an employer used the tool, real inventory savings, a live LLM integration, or performance across datasets unless you have demonstrated those claims.

### 7. Two-minute interview explanation (practice in your own words)

“I wanted to build something that connected business analytics with practical retail decisions, based on my merchandising and operations experience. I used a public dataset from UCI, with more than half a million historical transaction lines. I prepared the data using Python, loaded it into SQLite, and created an interactive Streamlit dashboard for sales performance, customer behavior and market prioritization. I built a forecast with chronological validation to avoid data leakage, then added a limited natural-language assistant that routes questions to predefined SQL queries and reports evidence. My focus was not to let an AI invent numbers, but to make business answers traceable. The project also taught me how to separate observed business insights from claims that require additional cost, inventory or experimental data.”
