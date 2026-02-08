# Quick Start Guide - Databricks Production Support Agent

## 5-Minute Setup

### Step 1: Prerequisites
```bash
# Ensure Python 3.8+
python --version

# Ensure you have a Databricks workspace and API token
# Get your token from Databricks: Settings → User Settings → Access Tokens
```

### Step 2: Environment Setup
```bash
# Clone and navigate to the project
cd production-support-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure Credentials
Create a `.env` file in the project root:
```
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=your-api-token-here
EMAIL_PASSWORD=your-email-password
```

Or set environment variables:
```bash
# On Linux/Mac
export DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
export DATABRICKS_TOKEN=your-api-token-here
export EMAIL_PASSWORD=your-email-password

# On Windows PowerShell
$env:DATABRICKS_HOST="https://your-workspace.cloud.databricks.com"
$env:DATABRICKS_TOKEN="your-api-token-here"
$env:EMAIL_PASSWORD="your-email-password"
```

### Step 4: Configure Agent Settings
Edit `config/config.yaml`:
```yaml
databricks:
  workspace_url: "https://your-workspace.cloud.databricks.com"

email:
  from_address: "your-email@company.com"
  source_team_email: "source-team@company.com"
```

### Step 5: Run the Agent
```bash
# Run locally
python -m src.agent

# Expected output:
# ============================================================
# PRODUCTION SUPPORT AGENT - EXECUTION SUMMARY
# ============================================================
# Total Failed Jobs Processed: X
# Jobs Retried: X
# Emails Sent: X
# Parameters Adjusted & Rerun: X
# Manual Review Required: X
```

## Usage Examples

### Example 1: Check for Failed Jobs Every Hour
Add to Databricks as a scheduled job:
```yaml
name: "Production Support Agent - Hourly"
new_cluster:
  spark_version: "11.3.x-scala2.12"
  node_type_id: "i3.xlarge"
  num_workers: 2
schedule:
  quartz_cron_expression: "0 0 * * * ?"  # Every hour
  timezone_id: "UTC"
tasks:
  - task_key: "run_agent"
    python_wheel_task:
      package_name: "production-support-agent"
      entry_point: "agent:main"
      parameters:
        lookback_minutes: 60
```

### Example 2: Test Error Detection
```python
from src.error_analyzer import ErrorAnalyzer

analyzer = ErrorAnalyzer('config/config.yaml')

# Test source file error
error = "No such file or directory: /data/sales.csv"
result = analyzer.analyze_error(error)
print(f"Category: {result['category']}")  # OUTPUT: source_file_missing
print(f"Action: {result['action']}")      # OUTPUT: send_email

# Test transient error
error = "Connection timeout after 30 seconds"
result = analyzer.analyze_error(error)
print(f"Category: {result['category']}")  # OUTPUT: transient_error
print(f"Action: {result['action']}")      # OUTPUT: retry
```

### Example 3: Run Agent with Custom Settings
```python
from src.agent import ProductionSupportAgent

# Initialize agent
agent = ProductionSupportAgent('config/config.yaml')

# Run agent for last 120 minutes
summary = agent.run_agent(lookback_minutes=120)

# Use results
if summary['retried'] > 0:
    print(f"Successfully retried {summary['retried']} jobs")

if summary['emails_sent'] > 0:
    print(f"Sent {summary['emails_sent']} notifications")

if summary['manual_review_required'] > 0:
    print(f"⚠️  {summary['manual_review_required']} jobs need manual review")
```

### Example 4: Upload Notebook to Databricks
```python
from databricks.sdk import WorkspaceClient

ws = WorkspaceClient()

# Upload the notebook
ws.workspace.upload(
    path="/Shared/production-support-agent",
    format="PYTHON",
    language="PYTHON",
    content=open("notebooks/production_support_agent.py", "rb").read()
)
```

## Testing

### Run Unit Tests
```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_error_analyzer.py

# Run with verbose output
python -m pytest -v tests/

# Run specific test
python -m pytest tests/test_error_analyzer.py::TestErrorAnalyzer::test_source_file_missing_detection
```

### Test Error Pattern Matching
```python
from src.error_analyzer import ErrorAnalyzer

analyzer = ErrorAnalyzer('config/config.yaml')

test_errors = [
    ("File not found: data.csv", "source_file_missing"),
    ("Connection timeout", "transient_error"),
    ("Invalid parameter value", "parameter_error"),
    ("Unknown database error", "unknown"),
]

for error_msg, expected_category in test_errors:
    result = analyzer.analyze_error(error_msg)
    status = "✓" if str(result['category']).split('.')[-1] == expected_category else "✗"
    print(f"{status} {error_msg[:40]:<40} → {result['category']}")
```

## Monitoring

### View Agent Logs
```bash
# Follow logs in real-time
tail -f logs/agent.log

# View last 50 lines
tail -50 logs/agent.log

# Search for errors
grep "ERROR" logs/agent.log
```

### Verify Email Configuration
```python
from src.email_handler import EmailHandler
import yaml

with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

handler = EmailHandler(config)

# Send test email
success = handler._send_email(
    to_addresses=["your-email@company.com"],
    subject="Test Email from Production Support Agent",
    body="If you received this, email configuration is working!"
)

print("Email configuration: ✓" if success else "Email configuration: ✗")
```

### Check Failed Jobs Manually
```python
from src.databricks_client import DatabricksClient

client = DatabricksClient()

# Get failed jobs from last 60 minutes
failed_jobs = client.get_failed_jobs(lookback_minutes=60)

for job in failed_jobs:
    print(f"Job {job['job_id']}: {job['state_message']}")
    
    # Get detailed error info
    details = client.get_job_run_details(job['run_id'])
    print(f"  Error: {details['error_summary']}")
```

## Troubleshooting

### "No failed jobs found"
This is normal if:
- Your jobs are running successfully
- Your lookback window is too small
- Jobs are in other workspaces

### "Import databricks.sdk not found"
```bash
# Make sure to install requirements
pip install -r requirements.txt

# Verify installation
python -c "from databricks.sdk import WorkspaceClient; print('✓ Databricks SDK installed')"
```

### "Email not sending"
```python
# Verify SMTP credentials
import os
print(f"From Address: {os.getenv('EMAIL_PASSWORD') and '***' or 'NOT SET'}")
print(f"Host: {os.getenv('DATABRICKS_HOST')}")
print(f"Token: {os.getenv('DATABRICKS_TOKEN') and '***' or 'NOT SET'}")
```

### "Databricks API error"
1. Verify token is valid (hasn't expired)
2. Check workspace URL is correct
3. Ensure token has necessary permissions
4. Check network connectivity to Databricks

## Next Steps

1. **Customize Error Patterns** - Add industry-specific patterns to `config/config.yaml`
2. **Adjust Actions** - Modify remediation logic in `src/agent.py`
3. **Set Up Scheduling** - Create Databricks job for hourly/daily runs
4. **Monitor Results** - Track execution summary and logs
5. **Extend Functionality** - Add custom actions or integrations

## Support

- 📖 Full documentation: See `README.md`
- 🐛 Issues: Check logs in `logs/agent.log`
- 🔧 Configuration: Edit `config/config.yaml`
- 📝 Code: See comments in `src/` files

## Quick Reference

| Task | Command |
|------|---------|
| Run agent once | `python -m src.agent` |
| Run tests | `python -m pytest tests/` |
| View logs | `tail -f logs/agent.log` |
| Check config | `cat config/config.yaml` |
| Update dependencies | `pip install -r requirements.txt --upgrade` |

Happy monitoring! 🚀
