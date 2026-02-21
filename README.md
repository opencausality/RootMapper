<div align="center">

# 🗺️ RootMapper

**Stop treating symptoms. Fix root causes.**

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/your-username/rootmapper/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/rootmapper/actions)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

RootMapper extracts **causal chains** from support tickets. It maps the product problem space structurally: which UI confusions cause which workarounds which trigger which account locks which generate which ticket types.

[The Problem](#-the-core-problem) · [Quick Start](#-quick-start) · [How It Works](#-how-it-works) · [Example Output](#-example-output) · [LLM vs Causal](#-llm-vs-causal) · [API](#-api)

</div>

---

## 🧠 Philosophy

- 🏠 **Local-first** — Ollama is the default. Your ticket data never leaves your machine.
- 🎯 **Root cause focused** — Surfaces upstream problems, not downstream complaints.
- 📊 **Impact quantified** — Shows how many tickets would be eliminated by fixing X.
- 🔓 **Open source** — No vendor lock-in, works with any ticket system export.
- 🚫 **No telemetry** — All analysis happens locally. Zero data collection.

---

## 📖 The Core Problem

Product teams prioritize fixes based on **ticket volume** or **sentiment**. This is backwards.

The actual question is: **"Which single fix would eliminate the most downstream problems?"**

```
Traditional view:          RootMapper view:

500 tickets: "payment      confusing_error_msg
              failed"           │
200 tickets: "can't find        ▼
              refund"      user_retries_incorrectly
100 tickets: "account           │
              locked"           ▼
                           account_locked
Fix: payments (highest         │
     volume)                   ▼
                           cant_find_refund

                           Fix: error message → eliminates 800 tickets
```

**Why existing approaches fail:**

| Approach | Limitation |
|---|---|
| 📊 **Ticket analytics** | Counts symptoms, not causes. Highest-volume ≠ root cause |
| 🤖 **Pure LLMs** | Can classify tickets but can't discover causal chains |
| 📋 **Manual triage** | Humans can't hold 10,000 tickets in their head |

---

## 🚀 Quick Start

```bash
git clone [https://github.com/your-username/rootmapper.git](https://github.com/opencausality/RootMapper.git)
cd rootmapper
pip install -e ".[dev]"
cp .env.example .env    # Configure LLM provider (default: Ollama)
```

Run a root cause analysis:

```bash
rootmapper analyze \
  --input tickets.csv \
  --top 5 \
  --graph
```

---

## 🏗️ How It Works

```
Support Tickets (CSV or JSON)
              │
              ▼
     ┌────────────────┐
     │  LLM Extracts  │  ← Parse each ticket into structured
     │  Problems      │    problem_type + severity + prior_problems
     └────────────────┘
              │
              ▼
     ┌────────────────┐
     │  TF-IDF        │  ← Merge duplicate problems by text
     │  Clustering    │    similarity within same type
     └────────────────┘
              │
              ▼
     ┌────────────────┐
     │   Causal       │  ← Temporal precedence + co-occurrence
     │  Discovery     │    lift + LLM narrative signals
     └────────────────┘
              │
              ▼
     ┌────────────────┐
     │   Impact       │  ← Count tickets downstream of each
     │  Quantifier    │    root cause (no double-counting)
     └────────────────┘
              │
              ▼
       Prioritized Report
    + Interactive Causal DAG
```

1. **LLM Problem Extraction** — Each ticket is parsed by an expert-prompted LLM into a structured `problem_type`, `severity`, and `prior_problems` list. This captures the user's narrative of causation.

2. **TF-IDF Clustering** — Merges near-duplicate problems using cosine similarity within the same `problem_type`. Deduplicates ticket counts and preserves the earliest timestamp.

3. **Causal Discovery** — Three signals combined into a confidence score:
   - **Temporal precedence** (40%) — Problem A appears before Problem B in the timeline
   - **Co-occurrence lift** (30%) — P(B|A) / P(B) — how much A increases B likelihood
   - **Narrative signal** (30%) — LLM extracted "prior_problems" mentioning A→B

4. **Impact Quantification** — Finds graph nodes with low in-degree (upstream) and high downstream ticket counts. Ranks by `tickets × 10 + severity × 5 + descendants × 3`.

---

## 📊 Example Output

```console
$ rootmapper analyze -i tickets.csv --top 3 --graph

📂 Loading tickets from tickets.csv...
   1847 tickets loaded

🧠 Extracting structured problems via LLM...
   1623 problems extracted (24 failures)

📊 Clustering similar problems...
   47 unique problem types

🔗 Discovering causal chains...
   12 causal edges found

🎯 Identifying root causes...

========================================================
=== RootMapper Analysis Report ===
========================================================

Top 3 Root Causes by Impact:

1. CONFUSING_ERROR_MSG
   Description: Payment error says 'failed' with no details
   Downstream problems: 3
   Total tickets impacted: 847
   Average severity: 3.8
   Causal chain: confusing_error_msg → user_retries → account_locked → cant_find_refund

2. SLOW_MOBILE_SEARCH
   Description: Search takes 10+ seconds on mobile
   Downstream problems: 2
   Total tickets impacted: 523
   Average severity: 3.2
   Causal chain: slow_mobile_search → user_abandons_search → contacts_support

3. AMBIGUOUS_DELETE_BUTTON
   Description: Users accidentally delete data
   Downstream problems: 3
   Total tickets impacted: 412
   Average severity: 4.1
   Causal chain: ambiguous_delete_button → accidental_deletion → data_loss → recovery_request

✓ DAG saved to rootmapper_graph.html
```

---

## 🔬 LLM vs RootMapper

Give the same 1,500 tickets to a raw LLM and to RootMapper. Here's what you get:

### 🤖 Raw LLM Output

> *"I analyzed your tickets and found these top issues:*
> *1. Payment failures (523 tickets) — users report failed transactions*
> *2. Account lockouts (312 tickets) — users are locked out*
> *3. Refund requests (289 tickets) — users can't find refund option*
> *4. Duplicate charges (198 tickets) — users report multiple charges*
> *5. Slow search (147 tickets) — mobile search is slow"*

**Result:** A flat list sorted by volume. No structure. No causation.

### 🗺️ RootMapper Output

```
Root Cause #1: CONFUSING_ERROR_MSG (4 tickets directly)
   ├── user_retries (198 tickets)
   │   ├── duplicate_charges (198 tickets)
   │   └── account_locked (312 tickets)
   │       └── cant_find_refund (289 tickets)
   Total downstream impact: 801 tickets eliminated if fixed

Root Cause #2: SLOW_MOBILE_SEARCH (147 tickets)
   └── user_abandons_search (89 tickets)
   Total downstream impact: 236 tickets eliminated if fixed
```

**Result:** A causal DAG. The "small" error message problem causes 801 downstream tickets.

### The Comparison

| | Raw LLM | RootMapper |
|---|---|---|
| **What it tells you** | "Payment failures are #1" | "Confusing error message causes 801 tickets" |
| **Prioritization** | By volume (symptoms) | By upstream impact (causes) |
| **Causal chains** | ❌ Flat list | ✅ A → B → C → D discovered |
| **Downstream impact** | ❌ Not calculated | ✅ Exact ticket count per root |
| **Actionable fix** | "Fix payments" | "Rewrite the error message" |
| **False priority risk** | ⚠️ You fix symptoms forever | ✅ One fix eliminates the chain |

**The gap between symptom and cause is where bad prioritization lives. RootMapper closes that gap.**

---

## 🌐 API

### CLI

```bash
rootmapper analyze -i tickets.csv --top 5 --graph
rootmapper providers
rootmapper --version
```

### REST API

```bash
uvicorn rootmapper.api.server:app --reload
```

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check + version |
| `GET` | `/providers` | Available LLM providers |
| `POST` | `/analyze` | Full root cause analysis |

### Input Format

CSV with two required columns: `ticket_id` and `text`. Optional: `timestamp`, `severity`, `user_id`, `tags`.

```csv
ticket_id,timestamp,text,severity
T001,2025-02-01T10:00:00Z,"Payment error says 'failed' with no details",4
T002,2025-02-01T11:30:00Z,"Account locked after too many retries",5
```

---

## ⚙️ Supported Providers

| Provider | Config | Notes |
|---|---|---|
| `ollama` | Default | Local, private, free |
| `openai` | `OPENAI_API_KEY` | GPT-4o recommended |
| `anthropic` | `ANTHROPIC_API_KEY` | Claude 3.5 Sonnet |
| `groq` | `GROQ_API_KEY` | Fast inference |
| `mistral` | `MISTRAL_API_KEY` | Open-weight models |
| `together` | `TOGETHER_API_KEY` | Llama, Mixtral |

---

## 🧪 Testing

43 tests across 7 modules — all passing:

```console
$ pytest tests/ -v

tests/test_api.py ...                         [  6%]
tests/test_causal.py .....                    [ 18%]
tests/test_cli.py .....                       [ 30%]
tests/test_clustering.py ......               [ 44%]
tests/test_data.py ..........                 [ 67%]
tests/test_extraction.py ........             [ 86%]
tests/test_impact.py ......                   [100%]

============= 43 passed in 2.32s =============
```

| Module | Tests | What's Verified |
|---|---|---|
| `test_data.py` | 10 | CSV/JSON loading, missing columns, timestamps, validation |
| `test_extraction.py` | 8 | JSON parsing, markdown fences, severity clamping, prior_problems |
| `test_clustering.py` | 6 | TF-IDF merging, type separation, timestamp + prior preservation |
| `test_causal.py` | 5 | Temporal precedence, co-occurrence lift, narrative boost |
| `test_impact.py` | 6 | Root cause ID, downstream counting, ticket dedup, ranking |
| `test_cli.py` | 5 | Version, providers, missing args, file errors |
| `test_api.py` | 3 | Health, providers, validation errors |

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details.

---

<div align="center">

*"Stop treating symptoms. Fix root causes."*

</div>
