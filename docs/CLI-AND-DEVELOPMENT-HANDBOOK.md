# KnowVault V3 — Terminal CLI & Enterprise Engineering Handbook

> **Author & System Owner:** Vijay Paliwal / SHIVAM ITCS  
> **Platform Version:** KnowVault V3 Enterprise Dual-Runtime Platform  
> **Target Audience:** Principal Architects, Systems Engineers, DevOps Leads  
> **Doctrine:** Terminal Fluency over GUI Abstractions — Speed, Reproducibility & Deep OS Visibility  

---

## Executive Overview

Modern enterprise AI platforms bridge compiled runtimes (.NET 8 LTS), interpreted dynamic servers (Python 3.11+ / FastAPI), asynchronous web frontends (Node.js 20 / React 18 / Vite), and multi-engine databases (PostgreSQL 16 + pgvector, Qdrant, Redis).

GUI menus hide operational ground truth. This handbook documents the definitive command-line toolkit to build, test, profile, inspect, and run KnowVault V3 across Windows (PowerShell) and Linux (Bash).

---

## PART A: General Operating System & Shell Commands

### 1. File & Directory Navigation and Inspection

| Concept / Task | Linux / Bash / macOS | Windows PowerShell | Architectural Notes & Senior Pro-Tips |
| :--- | :--- | :--- | :--- |
| **List Directory** | `ls -la` | `Get-ChildItem` or `dir` | Lists entries. In PowerShell, `Get-ChildItem -Hidden` displays hidden configuration files like `.env`. |
| **Current Path** | `pwd` | `(Get-Location).Path` | Prints Working Directory absolute path. Vital for resolving Python `sys.path`. |
| **Change Directory** | `cd path/to/dir` | `Set-Location path/to/dir` | Moves session into target folder. |
| **Create Folder Tree** | `mkdir -p a/b/c` | `New-Item -ItemType Directory -Path a\b\c -Force` | Creates parent directories idempotently without throwing errors. |
| **Recursive Delete** | `rm -rf dir/` | `Remove-Item -Recurse -Force dir` | Bypasses recycle bin and permanently purges targets. |

---

### 2. Process Management, Ports & Socket Diagnostics

| Task | Linux / Bash | Windows PowerShell | Diagnostic Reality |
| :--- | :--- | :--- | :--- |
| **Check Port 8090 (API)** | `lsof -i :8090` or `ss -tulpn \| grep 8090` | `Get-NetTCPConnection -LocalPort 8090 -ErrorAction SilentlyContinue` | Verifies whether the Python FastAPI service is actively listening. |
| **Check Port 8085 (.NET Gateway)** | `lsof -i :8085` | `Get-NetTCPConnection -LocalPort 8085 -ErrorAction SilentlyContinue` | Checks .NET edge gateway listener state. |
| **Find Process by Port** | `fuser 8090/tcp` | `(Get-NetTCPConnection -LocalPort 8090).OwningProcess` | Retrieves PID locking a port. |
| **Kill Process by PID** | `kill -9 <PID>` | `Stop-Process -Id <PID> -Force` | Sends unconditional termination signal to free bound ports. |

---

## PART B: KnowVault V3 Development & Verification Workflow

### 1. Automated Verification Suite

```powershell
# 1. Run all 24 pytest integration tests in sub-second time
python -m pytest tests/ -v

# 2. Run release-blocking Evals Gate (Recall@5, Faithfulness, Refusal)
python -m evals.run_evals

# 3. Verify all guardrails in standalone mode
python -m guardrails.selfcheck
```

### 2. Service Execution Commands

```powershell
# Launch Python FastAPI Core in local simulation mode
python -m uvicorn services.api.app.main:app --host 0.0.0.0 --port 8090 --reload

# Launch .NET 8 Edge Gateway
Set-Location apps/gateway-dotnet
dotnet run

# Launch Modern React 18 Frontend
Set-Location frontend
npm run dev
```
