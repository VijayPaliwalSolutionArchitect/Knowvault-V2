# KnowVault V3 — VPS Production Deployment Guide

Deploying KnowVault V3 on a Linux VPS (Ubuntu 22.04 / 24.04 LTS) with Docker Compose and Caddy AutoHTTPS.

---

## 1. System Requirements

- **CPU:** 4 vCPU minimum (8 vCPU recommended for deep document indexing).
- **RAM:** 16 GB minimum (32 GB recommended).
- **Disk:** 100 GB NVMe SSD.
- **OS:** Ubuntu 22.04 / 24.04 LTS.

---

## 2. Step-by-Step Installation

```bash
# 1. Update OS and install Docker
sudo apt-get update && sudo apt-get upgrade -y
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 2. Clone repository
git clone https://github.com/SHIVAM-ITCS/KnowVault.git /opt/knowvault
cd /opt/knowvault

# 3. Configure production environment
cp .env.example .env
nano .env # Set production SECRET_KEY, DB passwords, and domain names

# 4. Launch multi-service stack
docker compose up --build -d

# 5. Verify deployment health
curl http://localhost:8085/health    # .NET Gateway
curl http://localhost:8090/healthz   # Python Core
curl http://localhost:3000           # Web UI
```
