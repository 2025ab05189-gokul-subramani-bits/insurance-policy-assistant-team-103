# Architecture — P27 Insurance Policy Explanation Assistant

## Diagram 1 — Overall architecture (layers)

```mermaid
flowchart LR
    U([User]) -->|text| UI["Interface layer<br/>CLI (cli.py) · Streamlit (web.py)"]
    UI --> ORCH

    subgraph ORCH["Orchestration layer — dialogue.py (L1–L3)"]
        direction TB
        IV["Input validation<br/>guardrails.check_input"] --> IR["Intent router<br/>(rules)"]
        IR --> DM["Decision logic<br/>scope · clarify · rewrite"]
    end

    DM <-->|"READ / WRITE<br/>conversation state"| ST[("DialogueState<br/>active_policy · last_topic ·<br/>last_citations · pending_question ·<br/>history window")]
    DM -->|query + policy filter| RET["Semantic retriever (L6)<br/>retriever.py"]
    RET <--> VDB[("Chroma vector store<br/>62 clause chunks + metadata")]
    EMB["Embedding model<br/>all-MiniLM-L6-v2"] --- RET
    DM -->|"top-k clauses (≥ threshold)"| GEN["Grounded generator (L7–L8)<br/>generator.py<br/>extractive | OpenAI-compatible LLM"]
    GEN --> OV["Output validation<br/>citation check · disclaimer"]
    OV --> UI
    ORCH --> LOG[("JSONL trace logs<br/>evidence/logs")]

    subgraph OFF["Offline ingestion — ingest.py (L6)"]
        D["data/policies/*.md<br/>(synthetic)"] --> CH["Clause chunker"] --> E2["Embed"] --> VDB
    end
```

## Diagram 2 — Component-level per-turn flow (goal/action loop)

```mermaid
flowchart TD
    A[User message] --> B{check_input<br/>empty / too long /<br/>injection?}
    B -- blocked --> B1[Error reply<br/>intent=invalid_input]
    B -- ok, PII masked --> C{Intent router}
    C -- help/greeting/reset/exit --> C1[Canned reply;<br/>reset → WRITE new state]
    C -- show_source --> C2["READ state.last_citations<br/>→ fetch full clause text"]
    C -- question --> D["Detect explicit policy<br/>→ WRITE state.active_policy"]
    D --> D1{pending_question<br/>and reply is a<br/>policy name?}
    D1 -- yes --> D2["Resume pending question<br/>(READ + clear state.pending_question)"]
    D1 -- no --> E
    D2 --> E{Advice request?}
    E -- yes --> E1[Scoped refusal<br/>intent=advice_refusal]
    E -- no --> F["Follow-up rewrite<br/>READ state.last_topic<br/>'that' → 'Maternity Benefit'"]
    F --> G{state.active_policy<br/>known?}
    G -- no --> H["infer_policy: search all policies,<br/>compare best score per policy"]
    H -- "clear winner<br/>(margin ≥ 0.06)" --> I
    H -- ambiguous --> H1["Ask clarification<br/>WRITE state.pending_question"]
    H -- "best < 0.45" --> N
    G -- yes --> I["Retrieve top-k in policy<br/>(Chroma metadata filter)"]
    I --> J{best hybrid score<br/>≥ 0.45?}
    J -- no --> N["No-evidence / out-of-scope reply<br/>(no guessing)"]
    J -- yes --> K["Generate grounded answer<br/>extractive or LLM"]
    K --> L{LLM citations ⊆<br/>retrieved clauses?}
    L -- "no / LLM error" --> K2[Fallback to extractive]
    L -- yes --> M
    K2 --> M["Append disclaimer<br/>WRITE state.last_topic, last_citations,<br/>history (window = 4 turns)"]
    M --> O[Reply + JSONL trace]
```

## Component responsibilities and interfaces

| Component | File | Responsibility | Input → Output |
|---|---|---|---|
| Ingestion / chunker | `ingest.py` | Parse front-matter, split policy wording into one chunk per numbered clause, embed, store in Chroma | `*.md` → Chroma collection (`id=POLICY-x.y`, metadata: policy, section, clause, title) |
| Retriever | `retriever.py` | Dense cosine search + keyword-overlap re-rank (hybrid) with optional `policy_id` filter; `infer_policy()` decides winner/ambiguous | `query, policy_id?` → `list[Hit(chunk_id, similarity, text…)]` |
| Generator | `generator.py` | Turn retrieved clauses into a cited answer; validate LLM citations; fallback | `question, hits, history` → `Answer(text, citations, backend, notes)` |
| Guardrails | `guardrails.py` | Input validation, PII masking, injection/advice detection, disclaimer | `str` → `InputCheck` / final text |
| Dialogue manager | `dialogue.py` | Per-turn loop, intent routing, state read/write, clarification, follow-up rewrite, logging | `user_text` → `BotReply(text, intent, citations, trace)` |
| UIs | `cli.py`, `web.py` | Present conversation; debug view of trace/state | stdin / browser ↔ `InsuranceAssistant.respond()` |

## Conversation state (what is retained between turns)

| Field | Written when | Read when | Purpose |
|---|---|---|---|
| `active_policy` | user names a policy, or retrieval infers one | every question | scope retrieval with metadata filter (task state) |
| `last_topic` | after every grounded answer (title of top clause) | follow-up rewrite | resolves "that/it" → e.g. "Maternity Benefit" |
| `last_citations` | after every answer | `show source` | return full clause text of the previous answer |
| `pending_question` | clarification asked | next turn names a policy | resume the original question (slot filling) |
| `history` (last 4 turns) | every turn | LLM prompt (last 2 turns) | short-term dialogue memory |

State lives outside the model (stateless model, stateful system — Session 3), so it works identically with the extractive and LLM back-ends.

## Technology choices

| Need | Choice | Why | Alternatives considered |
|---|---|---|---|
| Language | Python 3.11 | Course requirement; best NLP ecosystem | — |
| Vector store | Chroma (persistent, local) | Suggested stack for P27; metadata filtering by policy; zero infra | FAISS (no metadata filter built-in) |
| Embeddings | `all-MiniLM-L6-v2` (384-d) | Small (≈90 MB), CPU-fast (~10 ms/query), good semantic quality for short clauses, free | OpenAI embeddings (cost, key, network) |
| Generator | Extractive default; optional OpenAI-compatible LLM (e.g. Ollama `qwen2.5:1.5b-instruct`) | Extractive = deterministic, reproducible, zero cost, can't hallucinate. LLM = more fluent; guarded by citation validation + fallback | Always-on hosted LLM (cost, key, non-determinism) |
| Dialogue control | Rule-based router + explicit state machine | Transparent and testable; the LLM never decides control flow | LLM agent with tools (Phase II candidate) |
| UI | CLI + Streamlit | CLI for reproducible demo; Streamlit shows state & evidence live | FastAPI (no UI needed for Phase I) |

### Latency, reliability, cost
* **Latency**: retrieval + extractive generation is local CPU work (see `latency_ms` in transcripts); first call includes one-time model load.
* **Reliability**: similarity threshold prevents ungrounded answers; LLM output is rejected if it cites clauses not retrieved; LLM/network errors fall back to extractive; missing index raises a clear setup error.
* **Cost**: ₹0 by default (local embeddings, extractive answers). With an LLM, one call per answered turn with ≤4 clauses of context (~600–900 tokens).
