# REFERENCE CARD - Production Support Agent

## 📋 QUICK COMMANDS

```bash
# Setup
cd "D:\gitProjects\production support agent"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Configuration
notepad config/config.yaml
notepad .env

# Testing
python -m pytest tests/ -v

# Run Agent
python -m src.agent

# Verify Installation
python -c "from src.error_analyzer import ErrorAnalyzer; print('✓ Installation OK')"
```

---

## 📁 KEY FILES AT A GLANCE

| File | What It Does | Edit? | Run? |
|------|-------------|-------|------|
| config/config.yaml | All settings | ✏️ YES | No |
| .env | Credentials | ✏️ YES | No |
| src/agent.py | Main logic | Code review | python -m src.agent |
| src/error_analyzer.py | Error detection | Extend | No |
| tests/test_error_analyzer.py | Tests | Add tests | pytest |
| notebooks/production_support_agent.py | Databricks | Upload | Databricks |

---

## 🎯 ERROR CATEGORIES

| Category | Pattern | Action |
|----------|---------|--------|
| **Source Missing** | "file not found", "no such file" | Email alert |
| **Transient** | "timeout", "connection refused" | Auto-retry |
| **Parameter** | "invalid parameter", "schema mismatch" | Adjust & rerun |
| **Unknown** | No match | Manual review |

---

## ⚙️ CONFIGURATION CHECKLIST

- [ ] Databricks workspace URL set
- [ ] Databricks token in .env or environment
- [ ] Email credentials configured
- [ ] Source team email address set
- [ ] Error patterns customized (optional)
- [ ] Retry settings adjusted (optional)

---

## 🚀 DEPLOYMENT OPTIONS

### Local Scheduling
```bash
# Windows Task Scheduler or Linux Cron
python "D:\gitProjects\production support agent\src\agent.py"
```

### Databricks Job
1. Upload: `notebooks/production_support_agent.py`
2. Create job in Databricks UI
3. Set schedule: Hourly/Daily
4. Configure parameters

### CI/CD Pipeline
```yaml
# Example: GitHub Actions, GitLab CI, etc.
schedule:
  - cron: "0 * * * *"  # Hourly
script:
  - python -m src.agent
```

---

## 🔍 MONITORING

### View Logs
```bash
tail -f logs/agent.log              # Real-time
tail -100 logs/agent.log            # Last 100 lines
grep ERROR logs/agent.log           # Errors only
```

### Check Status
```python
from src.agent import ProductionSupportAgent
agent = ProductionSupportAgent('config/config.yaml')
result = agent.run_agent()
print(f"Jobs processed: {result['total_failed_jobs']}")
print(f"Actions taken: {result['retried'] + result['parameters_adjusted']}")
```

---

## 🐛 TROUBLESHOOTING

| Issue | Check | Solution |
|-------|-------|----------|
| Import error | Packages installed? | `pip install -r requirements.txt` |
| No jobs found | Looking back far enough? | Increase `lookback_minutes` |
| Email not sending | Credentials correct? | Verify SMTP settings |
| Auth failure | Token valid? | Regenerate Databricks token |
| Tests failing | Python 3.8+? | Check `python --version` |

---

## 🔧 CUSTOMIZATION

### Add Error Pattern
**File**: `config/config.yaml`
```yaml
error_patterns:
  my_error:
    - "my error message"
    - "another pattern"
```

### Add Action Handler
**File**: `src/agent.py`
```python
elif action == 'my_action':
    self._handle_my_action(job, summary)
```

### Adjust Retry Logic
**File**: `src/agent.py`
```python
self.max_retries = 5  # Change from 3
self.retry_delay = 120  # Change from 60
```

---

## 📊 EXPECTED OUTPUT

```
============================================================
PRODUCTION SUPPORT AGENT - EXECUTION SUMMARY
============================================================
Total Failed Jobs Processed: 5
Jobs Retried: 2
Emails Sent: 1
Parameters Adjusted & Rerun: 1
Manual Review Required: 1
============================================================
```

---

## 🎓 CODE EXAMPLES

### Example 1: Check Error Detection
```python
from src.error_analyzer import ErrorAnalyzer

analyzer = ErrorAnalyzer('config/config.yaml')

# Test cases
tests = [
    "File not found: data.csv",
    "Connection timeout",
    "Column 'id' not found",
    "Random error"
]

for error in tests:
    result = analyzer.analyze_error(error)
    print(f"{error[:30]:<30} → {result['category']}")
```

### Example 2: Get Failed Jobs
```python
from src.databricks_client import DatabricksClient

client = DatabricksClient()
failed = client.get_failed_jobs(lookback_minutes=60)
for job in failed:
    print(f"Job {job['job_id']}: {job['state_message']}")
```

### Example 3: Send Test Email
```python
from src.email_handler import EmailHandler
import yaml

with open('config/config.yaml') as f:
    config = yaml.safe_load(f)

handler = EmailHandler(config)
handler._send_email(
    to_addresses=['test@example.com'],
    subject='Test',
    body='If you got this, email works!'
)
```

---

## 📈 METRICS TO TRACK

| Metric | Meaning | Target |
|--------|---------|--------|
| Total Jobs | Failed jobs found | Varies |
| Retried | Auto-fixed | High |
| Emails Sent | Alerts issued | Varies |
| Parameters Adjusted | Config fixed | Medium |
| Manual Review | Needs human | Low |

---

## ✅ DEPLOYMENT CHECKLIST

- [ ] Read QUICKSTART.md
- [ ] Install dependencies
- [ ] Configure config.yaml
- [ ] Set environment variables
- [ ] Run tests: `pytest tests/ -v`
- [ ] Run agent once: `python -m src.agent`
- [ ] Verify logs: `tail logs/agent.log`
- [ ] Upload to Databricks (optional)
- [ ] Create scheduled job (optional)
- [ ] Monitor first execution
- [ ] Adjust settings based on results

---

## 🆘 GETTING HELP

| Need | Find It | Time |
|------|---------|------|
| Quick start | QUICKSTART.md | 5 min |
| Everything | README.md | 20 min |
| Configuration | config/config.yaml | 5 min |
| Examples | QUICKSTART.md | 10 min |
| Code help | docstrings in src/ | varies |
| Troubleshooting | QUICKSTART.md | 10 min |

---

## 📞 SUPPORT CONTACTS

- **Code Issues**: Check inline docstrings
- **Configuration**: See config/config.yaml
- **Deployment**: See README.md
- **Testing**: Run pytest -v
- **General**: See QUICKSTART.md

---

## 🎯 SUCCESS INDICATORS

After running agent, you should see:
- ✅ Jobs detected
- ✅ Errors analyzed
- ✅ Actions taken
- ✅ Logs written
- ✅ Emails sent (if applicable)
- ✅ Summary generated

---

## 📋 FILE DESCRIPTIONS

| File | Size | Purpose |
|------|------|---------|
| agent.py | 340 lines | Orchestrator |
| error_analyzer.py | 160 lines | Error detection |
| databricks_client.py | 220 lines | API calls |
| email_handler.py | 180 lines | Notifications |
| test_error_analyzer.py | 250 lines | Tests |
| config.yaml | 40 lines | Settings |
| README.md | 350+ lines | Docs |
| QUICKSTART.md | 300+ lines | Setup |

---

## ⏱️ TYPICAL TIMELINE

| Task | Time | By |
|------|------|-----|
| Setup environment | 10 min | Dev |
| Configure settings | 5 min | DevOps |
| Run tests | 2 min | Dev |
| Test locally | 15 min | Dev |
| Deploy to Databricks | 10 min | DevOps |
| Monitor first run | 5 min | Ops |
| Fine-tune | varies | Team |

**Total Time to Production: ~1 hour**

---

**Version**: 1.0.0  
**Last Updated**: February 7, 2026  
**Status**: Ready for Production ✅

Keep this card handy for quick reference! 📌
