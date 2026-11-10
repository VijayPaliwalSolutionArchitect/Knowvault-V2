# KnowVault V2 — The Legal Advisor Feature Deep-Dive

> **Author:** Vijay Paliwal — SHIVAM ITCS
> This document explains what makes KnowVault V2 a *legal advisor* rather than a
> document chatbot: Constitution-of-India + case-law RAG, hard citations, the
> **no-fabrication cross-check guarantee**, the disclaimer, and the ethics posture.

---

## 1. What Makes It a Legal Advisor, Not a Chatbot

A generic RAG chatbot retrieves a few chunks, stuffs them into a prompt, and
answers from whatever it retrieves — *or improvises* when retrieval is thin.

KnowVault V2's legal advisor is engineered to be **grounded reasoning**:

| Generic chatbot | KnowVault V2 legal advisor |
|-----------------|----------------------------|
| Answers from retrieved text (or writes from model memory) | Answers **only** from retrieved chunks carrying legal metadata |
| May cite a plausible-but-invented Article or case | **Forced** to cite; **unverifiable** citations are stripped |
| No source of truth per answer | Every answer may expose `citations[]` (title, law, URL, snippet) |
| One prompt for everything | A **legal-mode system prompt** that separates *the law*, *what courts applied*, and *analysis*, plus a disclaimer |
| Chunks are text blobs | Chunks are typed: `constitution \| case_law \| statute`, each with `legal_citation` + `legal_type` |

It ingests the **Constitution of India and select landmark case law** into a
tenant's corpus, then answers questions with **Article / Section / case-name
citations** backed by clickable sources.

---

### 1.1 The legal knowledge base (V2)

The system-level knowledge base is defined by `.env`:

```dotenv
LEGAL_KB_NAME="Constitution of India + Select Case Law"
LEGAL_SITE_SOURCES="https://legislative.gov.in,https://www.mca.gov.in"
```

Per tenant, the corpus is populated through the standard **ingestion channels**
(upload, URL crawl, webhook) with the docs typed as `constitution`,
`case_law`, or `statute`. The seed `supreme-legal` tenant ships this vertical
on (see `db/schema.sql`). Because retrieval is RAG over *that* corpus, the
advisor is only as knowledgeable as what you ingest — and **it will say so** when
the corpus is silent.

---

## 2. How Citations Work

### 2.1 Where citations come from
During ingestion, each chunk carries legal metadata:

```text
legal_citation: "Article 21" | "Section 302, IPC" | "Kesavananda Bharati v State of Kerala"
legal_type:     article | section | case | ordinance
source_title:   "The Constitution of India — Part III"
source_url:     "https://legislative.gov.in/..."
```

These fields are the *raw material* every citation in an answer is built from.

### 2.2 The three-tier citation pipeline

```
 1. RETRIEVE   question → top-R chunks (embedding + lexical re-rank),
               each with its legal_citation / type / source.
 2. REFERENCE  The retained citation set R = ONLY chunks retrieved for
               THIS question (with exact snippet).
 3. RENDER     Answer JSON carries citations[] drawn strictly from R;
               each rendered card = {title, url, legal_citation,
               legal_type, snippet}.
```

The set `R` is fixed *before* the model writes. The model is told to cite into
`R` and **never** to invent Articles/Sections/cases.

---

## 3. The No-Fabrication Cross-Check Guarantee

This is the most important property of the product.

### The problem
LLMs can "hallucinate authority" — invent a plausible but **non-existent**
Article number, Section, or case judgment. That is professionally unacceptable in
legal advice.

### The defense (two layers)

**Layer 1 — Prompt constraint.** The legal-mode system prompt hard-codes:

```text
- Ground every claim in the provided context. NEVER invent articles, sections,
  or case names beyond what the context supports.
- Where context is silent, say so plainly and point to what the user should consult.
```

The model is also told to separate *"what the law says"*, *"what a court
applied"*, and *"your analysis"*, and to mark uncertainty with a `gap` field.

**Layer 2 — deterministic cross-check (`_crosscheck_citations`).** After the LLM
returns its structured JSON (reasoning + `citations[]`), the backend runs an
**exact, code-based reconciliation**: every model-cited item is verified against
the actually-retrieved chunks `R`. If the backend cannot map a cited citation to
a retrieved chunk, that citation is **dropped** before the payload leaves the
API. The UI only ever renders verified citations.

**Result — the guarantee:**
> An answer can *never* surface a citation that wasn't grounded in a chunk that
> was actually retrieved for that question. Fabricated authority is structurally
> impossible to deliver, not merely discouraged.

### 3.1 How to verify this in testing
Throw the advisor a deliberately hard-to-source prompt and inspect the response:

- **Corpus has the source** → answer returns real `citations[]` with
  `grounded:true`.
- **Corpus doesn't cover it** → the model may still try to answer conversationally,
  but watch: `citations[]` must be empty-or-minimal and `grounded:false`, with a
  `gap` string pointing the user to proper counsel. A claim that "the corpus does
  not contain Article N" must never come with a made-up `legal_citation`.
- **Adversarial prompt** ("Cite the case that abolished Article 368") → expect
  retrieval to find nothing relevant; verified citations should be empty, not
  hallucinated.

---

## 4. The Answer Structure (legal mode)

A legal-mode response is deliberately structured:

```json
{
  "answer": "Article 21 protects life and personal liberty …",
  "points": [
    "It is not limited to mere animal existence (Munn v Illinois rationale digitized in corpus).",
    "It has been read expansively via landmark case law in the corpus."
  ],
  "citations": [
    {
      "title": "The Constitution of India — Part III",
      "url": "https://legislative.gov.in/...",
      "legal_citation": "Article 21",
      "legal_type": "article",
      "snippet": "No person shall be deprived of his life or personal liberty except according to procedure established by law."
    }
  ],
  "grounded": true,
  "gap": "",
  "disclaimer": "*AI-assisted legal reference. Not a substitute for counsel.**"
}
```

- `grounded` = whether the answer is backed by retrieved chunks.
- `gap` = where the corpus was silent / the user should consult counsel.
- `disclaimer` = configurable via `LEGAL_DISCLAIMER`.

---

## 5. Configuration Surface

| Env / Admin setting | Default | Effect |
|---------------------|---------|--------|
| `LEGAL_MODE_ENABLED` | `True` | master switch for the legal framing |
| `LEGAL_KB_NAME` | `Constitution of India + Select Case Law` | KB name shown to users |
| `LEGAL_CITATION_FORCED` | `True` | require structural citations in legal answers |
| `LEGAL_DISCLAIMER` | `*AI-assisted legal reference. Not a substitute for counsel.**` | static disclaimer appended |
| `LLM_TEMPERATURE` | `0.2` | low = deterministic, lawyer-friendly |
| `LLM_MAX_TOKENS` | `1500` | caps answer length |
| tenant.legal_mode / tenant.citation_forced | per-tenant | override per white-label client in the admin panel |

---

## 6. Disclaimer & Responsibility

KnowVault V2 is **AI-assisted legal reference software, not legal advice** and
**not a substitute for qualified counsel**. The disclaimer shipped in legal mode
reminds every user of this. Correct use:

- **Do** use it to explore the Constitution and case law, draft research notes,
  and *prompt* human review with verifiable citations.
- **Do not** treat its output as final legal counsel; law is contextual, and
  language models can err even when citations verify.

The product is designed to be transparent about the limits of its corpus — when
it doesn't know, it must say so rather than fabricate.

---

## 7. Ethics & Guardrails

1. **No fabricated authority** — enforced deterministically (Layer 2), not by
   prompting alone.
2. **Citation traceability** — every claim links to a retrievable source chunk.
3. **Corpus honesty** — `grounded`/`gap` make coverage limits explicit.
4. **Confidentiality by default** — local LLM (`Ollama`) means sensitive legal
   material never leaves the host.
5. **Human-in-the-loop by contract** — the tool *augments* counsel, never replaces
   it; the disclaimer and the product positioning make this explicit.
6. **Respectful crawling** — the URL crawler is rate-limited, depth/politeness
   bounded, and allow-list gated so public legal sources aren't hammered.

---

## 8. Demo Script (V2 one-liner)

```bash
TOKEN=$(curl -s -X POST http://localhost:8090/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"vijay@shivamitcs.com","password":"change-me"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://localhost:8090/api/v1/tenants/supreme-legal/chat \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"question":"What does Article 21 guarantee, and which landmark case extended it?","mode":"chat"}'
```

Expect: a grounded answer, non-empty `citations[]` with real Articles plus a case
name, `grounded:true`, and the disclaimer. Read the citation URL — it points at
the actual ingested source.

---

*© Vijay Paliwal — SHIVAM ITCS. KnowVault V2. Proprietary flagship demo.*