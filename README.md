# Databricks Production Support AI Agent

An intelligent automation agent that monitors Databricks job failures and takes remedial actions based on error analysis.

## Overview

This AI agent monitors failed Databricks jobs and automatically:

1. **Identifies Error Root Causes** - Analyzes error messages to categorize issues
2. **Retries Transient Errors** - Automatically retries jobs that fail due to temporary issues
3. **Notifies Source Teams** - Sends alerts when source data files are missing
4. **Adjusts Parameters** - Modifies job parameters and reruns jobs when configuration issues are detected
5. **Escalates for Manual Review** - Flags complex issues that require human intervention

## Features

### Error Analysis
- **Source File Missing**: Detects missing or unavailable source files and notifies the source team
- **Transient Errors**: Identifies temporary failures (timeouts, connection issues) and retries automatically
- **Parameter Issues**: Recognizes parameter/schema/configuration problems and suggests corrections
- **Manual Review**: Escalates unknown or complex issues for human review

### Automated Actions
- ✅ Job Retry - Automatically resubmit failed jobs
- ✅ Email Notifications - Alert relevant teams about failures
- ✅ Parameter Adjustment - Modify and rerun jobs with corrected parameters
- ✅ Intelligent Decision Making - Based on error pattern analysis

### Monitoring & Reporting
- Comprehensive execution summary
- Detailed logging of all actions taken
- Email notifications for significant events
- Tracking of manual review items

## Project Structure

```
production-support-agent/
├── src/
│   ├── __init__.py                 # Package initialization
│   ├── agent.py                    # Main agent orchestrator
│   ├── error_analyzer.py           # Error analysis logic
│   ├── databricks_client.py        # Databricks API client
│   └── email_handler.py            # Email notification handler
├── notebooks/
│   └── production_support_agent.py # Databricks notebook version
├── config/
│   └── config.yaml                 # Configuration file
├── tests/
│   └── (test files)
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## Installation

### Prerequisites
- Python 3.8 or higher
- Databricks workspace with admin access
- Databricks API token
- SMTP email configuration (for email notifications)

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd production-support-agent
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
# .env file or environment
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=your-api-token
EMAIL_PASSWORD=your-email-password
```

4. **Update configuration**
Edit `config/config.yaml`:
- Set your Databricks workspace URL
- Configure email settings
- Add custom error patterns as needed
- Set email recipients

## Usage

### As a Python Script

```python
from src.agent import ProductionSupportAgent

# Initialize the agent
agent = ProductionSupportAgent('config/config.yaml')

# Run the agent to check for failed jobs in the last 60 minutes
summary = agent.run_agent(lookback_minutes=60)

# Results
print(f"Retried: {summary['retried']}")
print(f"Emails sent: {summary['emails_sent']}")
print(f"Parameters adjusted: {summary['parameters_adjusted']}")
```

### As a Databricks Notebook

1. Import the notebook `notebooks/production_support_agent.py` into your Databricks workspace
2. Configure the workspace and email settings in the first cells
3. Run all cells to execute the agent

### As a Scheduled Job

Create a Databricks job that runs the agent on a schedule:

```yaml
name: "Production Support Agent"
schedule:
  quartz_cron_expression: "0 0 * * * ?"  # Every hour
  timezone_id: "UTC"
tasks:
  - task_key: "run_agent"
    python_wheel_task:
      package_name: "production-support-agent"
      entry_point: "agent:main"
```

## Configuration

### config/config.yaml

```yaml
databricks:
  workspace_url: "https://your-workspace.cloud.databricks.com"
  # Token from DATABRICKS_TOKEN env var

agent:
  max_retries: 3                    # Max retry attempts
  retry_delay_seconds: 60           # Wait before retrying
  email_on_source_issue: true       # Send email for source file issues

email:
  smtp_server: "smtp.gmail.com"
  smtp_port: 587
  from_address: "your-email@company.com"
  source_team_email: "source-team@company.com"

error_patterns:
  source_file_missing:
    - "file not found"
    - "no such file"
    - "source file not available"
  
  transient_errors:
    - "timeout"
    - "temporarily unavailable"
    - "connection refused"
  
  parameter_errors:
    - "invalid parameter"
    - "parameter mismatch"
    - "schema mismatch"
```

## Architecture

For a complete technical overview of the system architecture, including:
- System component diagram
- Data flow sequence
- Error analysis decision tree
- Component relationships
- Security architecture
- Performance characteristics

👉 **See [ARCHITECTURE.md](./ARCHITECTURE.md)**

---

## How It Works

### 1. Job Detection
The agent queries Databricks for failed jobs in a configurable time window (default: last 60 minutes).

### 2. Hybrid Error Analysis
For each failed job, the agent uses a **hybrid approach**:

**Fast Path (60% of cases)** - Rule-Based Analysis
- Quick pattern matching (1ms)
- No API cost
- Source file missing, timeouts, known patterns

**Accurate Path (40% of cases)** - AI-Powered Analysis  
- Claude API for complex errors (2-5 seconds)
- Intelligent contextual analysis
- Reasoning and specific recommendations
- Cost: $0.01-0.05 per analysis

### 3. Action Execution
Based on analysis:

**Transient Error** (high confidence)
- Action: Retry the job
- Notification: Optional email to operations team

**Source File Missing** (very high confidence)
- Action: Send alert email to source team
- Details: Include file paths and timestamp

**Parameter/Configuration Error** (high confidence)
- Action: Suggest parameter adjustments and rerun
- Notification: Email with adjustment details

**Unknown Error** (low confidence)
- Action: Flag for manual review
- Escalation: Log for ops team review

### 4. Reporting
Agent generates comprehensive summary:
- Count of actions taken
- List of processed jobs
- Any errors encountered
- Recommendations for manual review

## Error Pattern Customization

Add custom error patterns to `config/config.yaml`:

```yaml
error_patterns:
  custom_pattern:
    - "your custom error pattern"
    - "another pattern to match"
  
  database_errors:
    - "table not found"
    - "database locked"
    - "transaction timeout"
```

Update `ErrorAnalyzer` in `src/error_analyzer.py` to handle new patterns:

```python
if self._matches_patterns(error_lower, custom_patterns):
    return {
        'category': ErrorCategory.CUSTOM_CATEGORY,
        'confidence': 0.85,
        'action': 'custom_action',
        'reason': 'Custom error detected'
    }
```

## Parameter Adjustment Logic

Customize parameter adjustment suggestions in `src/agent.py`:

```python
def _suggest_parameter_adjustments(self, error_message: str, job_config: Dict) -> Dict:
    adjustments = {}
    
    if 'timeout' in error_message.lower():
        adjustments['timeout_seconds'] = 7200
    
    if 'memory' in error_message.lower():
        adjustments['spark_driver_memory'] = '8g'
    
    return adjustments
```

## Monitoring & Alerts

The agent automatically sends emails for:
- **Source file missing**: Alerts source team immediately
- **Parameter adjustment**: Notifies ops team with adjustment details
- **Retry initiated**: Confirms automatic retry to ops team

Configure email recipients in `config/config.yaml`:

```yaml
email:
  source_team_email: "source-team@company.com"
  ops_team_email: "operations@company.com"
```

## Logging

Logs are written to both console and file (configured in `config/config.yaml`):

```yaml
logging:
  level: "INFO"
  file: "logs/agent.log"
```

View logs:
```bash
tail -f logs/agent.log
```

## Best Practices

1. **Test Error Patterns**: Validate custom error patterns against real error messages
2. **Monitor Email Delivery**: Verify SMTP credentials and recipient addresses
3. **Review Manual Items**: Regularly check jobs flagged for manual review
4. **Adjust Retry Count**: Increase for stable infrastructure, decrease for problematic areas
5. **Backup Configurations**: Version control your `config/config.yaml`
6. **Monitor Agent Logs**: Set up alerts for agent failures or unusual patterns

## Troubleshooting

### Agent Not Finding Failed Jobs
- Check Databricks token and workspace URL
- Verify lookback_minutes parameter
- Check job names and IDs in Databricks UI

### Emails Not Sending
- Verify SMTP credentials
- Check firewall rules for SMTP port (587)
- Confirm EMAIL_PASSWORD environment variable is set

### Parameter Adjustments Not Working
- Review error message patterns that trigger adjustments
- Check if job parameters are correctly named
- Verify Databricks job configuration

### High False Positives
- Review and refine error patterns in `config/config.yaml`
- Increase confidence thresholds
- Add more specific pattern matching

## Future Enhancements

- [ ] Integration with Generative AI for better error analysis
- [ ] Support for LangChain agents for more complex reasoning
- [ ] Machine learning model for error classification
- [ ] Slack/Teams integration for notifications
- [ ] Web dashboard for job monitoring
- [ ] Historical analysis of failure patterns
- [ ] Custom remediation actions per job
- [ ] A/B testing for parameter adjustments

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

[Your License Here]

## Support

For issues, questions, or suggestions:
- Open a GitHub issue
- Contact the team at [support-email]
- Check documentation at [wiki-url]

## Version History

- **v1.0.0** (Feb 2026) - Initial release
  - Job failure detection and analysis
  - Automatic retry for transient errors
  - Email notifications for source file issues
  - Parameter-based job adjustment
  - Comprehensive logging and reporting
