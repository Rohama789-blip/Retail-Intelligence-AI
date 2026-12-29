# Retail Intelligence AI Platform
Analyses a Pakistani retailer's sales and reviews, answers policy questions from its documents, and recommends actions using five LangGraph agents.

## Run
    cd backend
    pip install -r requirements.txt
    cp .env.example .env        # add GEMINI_API_KEY
    uvicorn main:app --reload   # open http://127.0.0.1:8000
    python -m pytest
`python core.py` regenerates the files in `processed/`.

## Structure
`frontend/`: index.html, style.css, app.js
`backend/`: main.py (API), core.py, rag.py, agents.py, data, knowledge_base, tests

## Technology
Python, Pandas, NumPy, Plotly, LangGraph, FastAPI, HTML, CSS, JavaScript, ChromaDB, Sentence Transformers, Gemini.

## Pages
Executive Dashboard (KPIs, filters, alerts) · Sales Analytics · Customer Feedback (CSV download) · Product Intelligence · Knowledge Base · AI Command Center (suggested questions, live agent steps) · Agent Operations

## Data
`data/`: orders, products and reviews CSVs. `knowledge_base/`: six policy and catalog files.

## Method
- 5,015 order rows, 15 exact duplicates removed, 5,000 orders. No invalid records found.
- Gross = units × price_pkr; net = gross × (1 − discount_pct/100). Only Completed orders count; Returned and Cancelled are excluded.
- examples.csv (25 labelled rows) is the reference for unseen wording. The 25 distinct dataset texts keep hand-checked labels; examples-only word matching agrees on 60.4% of reviews (`python validation.py`). README.txt was not provided.
- Defect rate = defect reviews / product reviews × 100. Investigate when above the overall rate.
- RAG: 400-character chunks, 80 overlap, content-hash IDs (no duplicate embeddings), cosine search. Without the vector stack, keyword search is used and labelled.
- Agents: the manager routes by keyword rules; specialists share state; Gemini writes the final answer. Without a key, a basic extractive answer is shown.

## Results
Net revenue PKR 96,508,360. Cooler earns the most. Earbuds lead defect complaints (37 of 112, 33.04%).

## Live demo
Ask the six example questions on the AI assistant page, then open Agent activity.

## Screenshots
Add after running locally.

## Limitations and future work
Keyword routing can miss unusual phrasing; an LLM router and a larger labelled validation set would help. Live Gemini and semantic embeddings have not been tested.
