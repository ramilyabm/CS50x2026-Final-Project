# AI Transformation: 10-Year Review
#### Video Demo: <https://youtu.be/7mgs-RBRgaE>
#### Description:

## What This Project Is

This is a full-stack, interactive strategy dashboard built for Go-To-Market (GTM)
professionals working in the AI and cloud technology sector. The project started as
a professional portfolio piece — a way to demonstrate analytical and technical
fluency to hiring managers for Sales Engineer and Technical Account Manager roles —
and was then re-architected from the ground up to meet CS50's computer science
requirements.

The core problem it solves: sales professionals entering the AI industry have no
single tool that combines market data, competitive proof points, sector ROI
benchmarking, and ready-to-use objection handling scripts. This dashboard provides
all of that in one place, backed by a real relational database and a live AI API.

---

## Files and What They Do

**`app.py`**
The main application file. Contains all Streamlit UI logic, tab rendering, Plotly
chart construction, CSS styling overrides, and the Google Gemini API integration.
Also contains all four CRUD database functions (save, read, update, delete) for the
Saved Playbook feature. This is the largest and most complex file in the project.

**`data_setup.py`**
A one-time setup script that reads raw CSV data files and loads them into a SQLite
database (`ai_strategy.db`). Creates seven tables: macro, roi, sector, parameters,
usecase, objections, internet — and one user table: saved_vault. Must be run before
launching the app for the first time.

**`ai_strategy.db`**
The SQLite relational database that powers the entire application. All visualizations
query from this database using `pandas.read_sql` and `sqlite3`. The `saved_vault`
table is the target of all CRUD operations in the Playbook feature.

**`.streamlit/secrets.toml`**
Stores the Google Gemini API key securely, outside of source code. This follows
standard security practice and prevents accidental key exposure in version control.

**`README.md`**
This file.

---

## Features and Technical Implementation

The app is organized into six tabs:

**1. Macro Trends**
Displays global AI spend (in $B) overlaid with EBIT margin impact (%) from 2016 to
2026 using a dual-axis Plotly chart. Two annotated eras — Experimental (2016–2022)
and Value/Agentic (2022–2026) — provide strategic context. Data is filtered
dynamically by a global year-range slider that affects all tabs simultaneously.

**2. Sector Maturity**
A horizontal bar chart showing median ROI by industry sector, with a red reference
line at the market average. Accompanied by a full data table showing legacy-era vs.
agentic-era AI use cases per sector.

**3. Company Proof Points**
A bubble scatter chart of 30+ corporate case studies plotted by AI category
(Infrastructure, Predictive, Agentic) and impact score (1–10). A jitter offset
(using `numpy.random.uniform`) prevents dot overlap. Detailed financial results are
shown in a searchable table below.

**4. Model Intelligence**
Two charts: a log-scale scatter plot of AI model parameter counts by developer over
time, and a dual-axis bar/line chart comparing MMLU reasoning scores vs. context
window sizes across major models (GPT-2 through GPT-4 and equivalents).

**5. AI Velocity**
Benchmarks the AI era against the Internet and SaaS eras across four metrics: time
to 100M users, peak infrastructure spend, revenue per employee, and startup entry
cost. Each metric is visualized as a grouped bar chart with source citations.

**6. Sales Enablement**
The most technically complex tab. Contains three sections:
- **Industry Use Cases**: Best-case and worst-case AI implementation cards,
  filterable by industry sector.
- **Objection Vault**: Validated objection/response pairs organized by department
  and stakeholder role (CISO, CFO, CTO, etc.).
- **AI Pitch Refiner**: Takes a custom user-entered objection, sends it to the
  Google Gemini API with a structured prompt, and returns a 3-sentence
  ROI-focused rebuttal. The response is held in `st.session_state` so it
  survives Streamlit's re-execution cycle and can be saved to the database.
- **My Saved Playbook**: A personal repository with full CRUD — save scripts,
  search by keyword, edit via form, and delete. Rendered in a two-column grid layout.

---

## Design Decisions

**SQLite over CSV**: I originally loaded data from static CSV files. Switching to
SQLite satisfied CS50's SQL requirement, enabled multi-table queries, and made the
CRUD Playbook feature possible. The tradeoff is a required setup step (`data_setup.py`),
but this mirrors how real applications separate data initialization from runtime logic.

**Streamlit over Flask**: The project's primary value is data visualization and
interactivity, not HTML templating. Streamlit let me apply CS50 concepts — Python,
SQL, REST APIs, state management — without rebuilding a frontend from scratch. For
a data-heavy application, this was the right tool.

**Gemini over OpenAI**: Google Gemini's free tier makes the AI Pitch Refiner
reproducible for anyone without incurring API costs. The integration pattern
(REST call → JSON response → session state → database commit) is identical to what
a production Sales Copilot tool would use.

**session_state for API responses**: Streamlit reruns the entire script on every
user interaction. Without session_state, the Gemini API response would be lost the
moment the user clicked "Save." Storing the response in `st.session_state` solved
this and was one of the most important architectural decisions in the project.

---

## AI Use Disclosure

AI tools (ChatGPT) assisted with: the session_state architecture pattern, the
numpy jitter technique for scatter plot readability, prompt engineering
structure, and dynamic table height calculations. All instances are cited in
comments within the source code, per CS50's Academic Honesty policy. All design
decisions, data modeling, feature logic, and implementation were my own.

---

## Stack

Python · Streamlit · SQLite · Plotly · Pandas · NumPy · Google Gemini API
