# KnowVault V3 — Windows 11 Development Setup Guide

Setting up a complete, zero-dependency local development environment on Windows 11.

---

## 1. Prerequisites

- **Python:** Python 3.11+ (Python 3.14 compatible).
- **Node.js:** Node.js 18+ or 20+ LTS with npm.
- **Git:** Git for Windows.
- **.NET SDK (Optional for gateway build):** .NET 8.0 SDK.

---

## 2. Quick Local Setup

```powershell
# 1. Open PowerShell in KnowVault root directory
Set-Location "C:\Vijay-Projects\KnowVault - V2"

# 2. Install Python dependencies
python -m pip install -r services/api/requirements.txt

# 3. Run verification tests
python -m pytest tests/ -v

# 4. Start Core API (port 8090)
python -m uvicorn services.api.app.main:app --host 0.0.0.0 --port 8090 --reload

# 5. Start React Frontend (in second terminal)
Set-Location frontend
npm install
npm run dev # Open http://localhost:5173
```
