# KnowVault V3 — Comprehensive System Architecture, Runtime & Structural Blueprint

> **System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Target Audience:** Enterprise Solution Architects, Security Reviewers, Core Developers  
> **Status:** Production-Ready & Tested (24/24 Pytests Green · 4 Guardrails Passed · Evals Gate Green)  

---

## Table of Contents
1. [Executive System Topology & 5-Band Architecture](#1-executive-system-topology--5-band-architecture)
2. [Module Connections & Inter-Service Data Contracts](#2-module-connections--inter-service-data-contracts)
3. [Runtime Execution Lifecycles](#3-runtime-execution-lifecycles)
   - [3.1 Read Path: Hybrid RAG & Synthesis Flow](#31-read-path-hybrid-rag--synthesis-flow)
   - [3.2 Write Path: Ingestion & Connector Synchronization](#32-write-path-ingestion--connector-synchronization)
4. [State Machine Diagrams](#4-state-machine-diagrams)
   - [4.1 Conversational Query State Machine](#41-conversational-query-state-machine)
   - [4.2 5-Pool Budget Router State Machine](#42-5-pool-budget-router-state-machine)
5. [Payload Schemas & Telemetry Specifications](#5-payload-schemas--telemetry-specifications)
6. [Extensibility & Customization Architecture](#6-extensibility--customization-architecture)

---

## 1. Executive System Topology & 5-Band Architecture

```mermaid
flowchart TB
    subgraph Band1["Band 1: Edge Ingress Gateway (.NET 8 LTS — Port 8085)"]
        GW["mTLS Ingress Proxy"]
        RL["Token-Bucket Rate Limiter"]
        HMAC["Webhook HMAC-SHA256 Verifier"]
        STREAM["File Upload Stream Proxy (50MB Cap)"]
        GW --> RL --> HMAC --> STREAM
    end

    subgraph Band2["Band 2: Enterprise Connectors Hub"]
        OD["Microsoft OneDrive & SharePoint"]
        GD["Google Drive Workspace"]
        CF["Atlassian Confluence"]
        S3["AWS S3 / MinIO Storage"]
    end

    subgraph Band3["Band 3: Core Intelligence & RAG (Python FastAPI — Port 8090)"]
        AUTH["JWT Multi-Tenant Authenticator"]
        GRD["Guardrails Pipeline (Input, Injection, PII, RBAC)"]
        RAG["Hybrid RAG Engine (BM25 + Dense + RRF)"]
        REF["Refusal Policy Gate (Score Floor 0.25)"]
        ROUT["5-Pool Dynamic AI Router"]
        MCP["FastMCP Tool Server"]
        AUTH --> GRD --> RAG --> REF --> ROUT
    end

    subgraph Band4["Band 4: Data & Persistence"]
        PG["PostgreSQL 16 + pgvector"]
        QD["Qdrant Vector Database"]
        RD["Redis 7 Session Cache"]
    end

    subgraph Band5["Band 5: Client Surfaces (React 18 / Vite — Port 5173 / 3000)"]
        PORT["Client Org Portal (Dual Profile Switcher)"]
        ADMIN["SHIVAM Admin Console (Connectors, Budgets, Evals)"]
    end

    STREAM --> AUTH
    Band2 --> PG & QD
    ROUT --> PORT & ADMIN
```

---

## 2. Runtime Execution Lifecycles

### 3.1 Read Path: Hybrid RAG & Synthesis Flow
1. **Ingress:** Client submits prompt via React Org Portal or .NET Gateway reverse proxy.
2. **Guardrail Sanitization:** `InputValidator` checks length, null bytes, and SQLi; `PromptInjectionFilter` detects jailbreaks; `PIIRedactor` scrubs PAN, Aadhaar, and SSNs.
3. **Operational Profile Resolution:** Query resolves tenant default or request-specified profile (`legal` vs `enterprise`).
4. **Permission-Scoped Filtering:** Candidate chunks in PostgreSQL/Qdrant are pre-filtered by `tenant_id` and user team ACLs before ranking.
5. **Multi-Leg Hybrid Scoring:**
   - Leg A: Dense vector similarity (`bge-m3`).
   - Leg B: Lexical token matching (stemmed BM25).
6. **Reciprocal Rank Fusion:** Dense and sparse candidate lists are merged via RRF (\( k=60 \)) and scored with cross-encoder weights.
7. **Refusal Gate:** If top score < 0.25, the engine returns an immediate grounded refusal.
8. **Routing & Generation:** 5-Pool Router resolves the query class, checks tenant budget ledger, calls model, records tokens and cost, and verifies statutory citations.
9. **Egress:** Grounded response returned with clickable citation cards and trace ID.

---

## 3. State Machine Diagrams

### 4.1 Conversational Query State Machine

```mermaid
stateDiagram-v2
    [*] --> IngressReceived
    IngressReceived --> ValidatingGuardrails
    ValidatingGuardrails --> Blocked: Injection or Malicious Input
    ValidatingGuardrails --> ScrubbingPII: Clean Input
    ScrubbingPII --> ResolvingProfile
    ResolvingProfile --> PermissionFiltering
    PermissionFiltering --> HybridScoring: Dense + BM25
    HybridScoring --> RefusalGate
    RefusalGate --> Refused: Confidence < 0.25
    RefusalGate --> RoutingModel: Confidence >= 0.25
    RoutingModel --> FallbackChoreography: Budget Breached
    RoutingModel --> ModelExecution: Within Budget
    FallbackChoreography --> ModelExecution: Fallback Tier Selected
    ModelExecution --> CitationVerification
    CitationVerification --> Completed
    Refused --> Completed
    Blocked --> [*]
    Completed --> [*]
```
