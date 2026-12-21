# Server Deployment Guide

## Server Information

- **Server IP**: 172.22.2.100:22
- **Access**: SSH with key-based authentication
- **Purpose**: Host MCP server, run ML inference, batch processing

## Deployment Options

### Option 1: MCP Server on Server (Recommended for Production)

**Architecture**:
```
Local Machine                    Server (172.22.2.100)
┌─────────────┐                 ┌─────────────────────┐
│ Agent       │───MCP over───►  │ MCP Server          │
│ (local)     │   SSH tunnel    │ hg-mc-auto          │
└─────────────┘                 │ + ML models         │
                                │ + Data processing   │
                                └─────────────────────┘
```

**Setup Steps**:

1. **SSH key setup** (one-time):
```bash
# Generate SSH key if not exists
ssh-keygen -t ed25519 -C "hg-mc-auto-server"

# Copy public key to server
ssh-copy-id user@172.22.2.100
```

2. **Install hg-mc-auto on server**:
```bash
# SSH to server
ssh user@172.22.2.100

# Clone repository
git clone https://github.com/IGeochemCloud/Hg-MC-Auto.git
cd Hg-MC-Auto

# Create virtual environment
python3 -m venv hg-mc-auto
source hg-mc-auto/bin/activate

# Install package
pip install -e ".[mcp]"
```

3. **Start MCP server**:
```bash
# On server, start MCP server in background
nohup hgmc mcp --action stdio > mcp_server.log 2>&1 &

# Or use systemd service for production
sudo systemctl enable hg-mc-auto-mcp
```

4. **Connect from local machine**:
```bash
# Create SSH tunnel
ssh -L 8000:localhost:8000 user@172.22.2.100 -N

# Or use MCP client directly with SSH
```

### Option 2: Full Workflow on Server (Recommended for Batch Processing)

**Architecture**:
```
Local Machine                    Server (172.22.2.100)
┌─────────────┐                 ┌─────────────────────┐
│ CLI/Agent   │───SSH───►       │ Full workflow       │
│ (local)     │   execute       │ + Data              │
└─────────────┘                 │ + Models            │
                                │ + Results           │
                                └─────────────────────┘
```

**Setup Steps**:

1. **Data sync** (use rsync for large datasets):
```bash
# Sync data to server
rsync -avz data/ user@172.22.2.100:/path/to/hg-mc-auto/data/

# Sync results back
rsync -avz user@172.22.2.100:/path/to/hg-mc-auto/results/ results/
```

2. **Run batch processing**:
```bash
# SSH and run batch
ssh user@172.22.2.100 << 'EOF'
cd /path/to/hg-mc-auto
source hg-mc-auto/bin/activate

# Run prediction on validation dataset
python src/4_ML_Predict.py --input data/validation\ dataset.xlsx --output results/batch_predictions.csv

# Run empirical model
python src/3_Empirical_model.py --input data/validation\ dataset.xlsx --output results/empirical_results.csv
EOF
```

### Option 3: Hybrid (Recommended for Development)

**Architecture**:
```
Local Machine                    Server (172.22.2.100)
┌─────────────┐                 ┌─────────────────────┐
│ Development │                 │ Production          │
│ - Code edit │───git push───►  │ - MCP server        │
│ - Testing   │                 │ - ML inference      │
│ - CLI       │                 │ - Batch processing  │
└─────────────┘                 └─────────────────────┘
```

**Setup Steps**:

1. **Clone repo on both machines**:
```bash
# Local
git clone https://github.com/IGeochemCloud/Hg-MC-Auto.git
cd Hg-MC-Auto
pip install -e ".[mcp]"

# Server
git clone https://github.com/IGeochemCloud/Hg-MC-Auto.git
cd Hg-MC-Auto
pip install -e ".[mcp]"
```

2. **Sync code via git**:
```bash
# Local: push changes
git push origin main

# Server: pull changes
git pull origin main
```

## Performance Comparison Setup

### Local vs Server Benchmark

To compare local and server deployment performance:

```python
# benchmark_deployment.py
import time
import subprocess
from pathlib import Path

def benchmark_local():
    """Benchmark local MCP execution."""
    start = time.time()
    result = subprocess.run(
        ["hgmc", "mcp", "--action", "stdio"],
        input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
        capture_output=True,
        text=True
    )
    return time.time() - start

def benchmark_server():
    """Benchmark server MCP execution via SSH."""
    start = time.time()
    result = subprocess.run(
        ["ssh", "user@172.22.2.100", "hgmc mcp --action stdio"],
        input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
        capture_output=True,
        text=True
    )
    return time.time() - start

# Run benchmarks
local_times = [benchmark_local() for _ in range(10)]
server_times = [benchmark_server() for _ in range(10)]

print(f"Local:  {sum(local_times)/len(local_times):.3f}s ± {max(local_times)-min(local_times):.3f}s")
print(f"Server: {sum(server_times)/len(server_times):.3f}s ± {max(server_times)-min(server_times):.3f}s")
```

## Monitoring and Maintenance

### Server Health Check

```bash
# Check if MCP server is running
ssh user@172.22.2.100 "pgrep -f 'hgmc mcp'"

# Check server resources
ssh user@172.22.2.100 "htop"

# Check disk space
ssh user@172.22.2.100 "df -h"

# Check logs
ssh user@172.22.2.100 "tail -100 /path/to/hg-mc-auto/mcp_server.log"
```

### Automated Backup

```bash
# Add to crontab on server
crontab -e

# Backup results daily at 3 AM
0 3 * * * rsync -avz /path/to/hg-mc-auto/results/ backup@backup-server:/backup/hg-mc-auto/
```

## Security Considerations

1. **SSH keys**: Use key-based authentication, disable password login
2. **Firewall**: Only allow SSH (22) and necessary ports
3. **Data**: Don't store raw instrument data on public servers
4. **API keys**: Use environment variables, never hardcode
5. **Updates**: Keep hg-mc-auto updated with `git pull`