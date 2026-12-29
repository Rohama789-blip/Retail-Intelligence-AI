# BazaarPulse: Retail Intelligence AI Platform

**Live Demo:** [Open Retail Intelligence AI](https://retail-intelligence-ai-rohamakulsoom789-7163.vercel.app)

AI-powered retail analytics and decision support for a Pakistani retailer. BazaarPulse turns sales data, customer reviews and company policies into dashboards, cited policy answers and recommendations.

## Features

- **Executive dashboard:** revenue, orders, feedback and defect indicators with date, category and city filters
- **Sales, customer and product intelligence:** trends, five-category review classification, defect rates and CSV download
- **Knowledge base:** policy search with source passages
- **AI command center:** five agents coordinated with LangGraph
- **Agent operations:** what each agent did for your questions
- **Productivity:** Ctrl+K command palette, sortable and exportable tables, chat history and export, presentation mode, light and dark themes

## Architecture

```
frontend (HTML, CSS, JavaScript, Plotly)
        |
FastAPI (backend/main.py)
        |
        +-- core.py    cleaning, analytics, classification
        +-- rag.py     chunking, ChromaDB retrieval
        +-- agents.py  LangGraph workflow, Gemini
```

| Agent | Responsibility |
|---|---|
| Manager | Routes each question and writes the final answer |
| Data Analyst | Revenue, product, city and monthly figures |
| Classification | Complaint categories and defect rates |
| Knowledge | Retrieves policy passages |
| Recommendation | Turns findings into actions |

The Manager routes with keyword rules. Gemini writes the final answer from the agents' results.

## Tech stack

Python, FastAPI, Pandas, NumPy, scikit-learn, LangGraph, ChromaDB, Sentence Transformers, Google Gemini, Plotly, HTML, CSS, JavaScript.

## Getting started

```bash
git clone https://github.com/Rohama789-blip/Retail-Intelligence-AI.git
cd Retail-Intelligence-AI/backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # add your GEMINI_API_KEY
uvicorn main:app --reload
```

Open http://127.0.0.1:8000.

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Enables written AI answers. Without it, basic extractive answers are shown. |
| `GEMINI_MODEL` | Optional model override |

Never commit your `.env` file.

## Deployment

**Live application:** https://retail-intelligence-ai-rohamakulsoom789-7163.vercel.app

`app.py` and `vercel.json` configure Vercel. Add `GEMINI_API_KEY` in the project's environment variables. The root `requirements.txt` leaves out ChromaDB and Sentence Transformers, so the Vercel build uses keyword search instead of semantic search.

## Data and method

- Data: orders, products, reviews and labelled examples in `backend/data/`; policies and product catalog in `backend/knowledge_base/`.
- Cleaning: 5,015 order rows, 15 exact duplicates removed, 5,000 orders.
- Net revenue = units x price x (1 - discount/100), completed orders only.
- Classification: the 25 distinct review texts have hand-checked labels; new wording is compared with `examples.csv`, then keywords. Word matching from the examples alone agrees with 60.4% of reviews.
- Defect rate = defect complaints / product reviews x 100.
- RAG: 400-character chunks with 80 overlap, content-hash IDs and cosine similarity.

## Key results

- Net revenue: PKR 96,508,360
- Top product by revenue: Cooler
- Most defect complaints: Earbuds (37 of 112 reviews, 33.04%)

## Example questions

1. Which product generated the highest revenue?
2. Which product received the most defect complaints?
3. What is the company's refund policy?
4. Which products should management investigate first?
5. Can a customer replace defective earbuds after five days?
6. Analyze customer complaints and recommend improvements based on company policies.

## Testing

```bash
cd backend
python -m pytest -q
python validation.py
```

## Screenshots

_To be added: Executive Dashboard and AI Command Center._

## Limitations and future work

- Keyword routing can miss unusual phrasing; an LLM router would help.
- Classification needs a larger labelled validation set.
- Chat history is stored only in the browser.

## Author

**Rohama Kulsoom**, Agentic AI & Data Solutions Developer, Karachi
[GitHub](https://github.com/Rohama789-blip) | [LinkedIn](https://www.linkedin.com/in/rohama-k-0b420b3a6/) | [Portfolio](https://rk-ai-solutions.figma.site/)
