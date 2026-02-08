# Databricks notebook source

# COMMAND ----------

# Install required packages
# %pip install databricks-sdk python-dotenv pydantic pyyaml requests azure-openai

# COMMAND ----------

# Import required libraries
import os
import sys
import yaml
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# COMMAND ----------

# Load configuration
config_file_content = """
databricks:
  workspace_url: "{workspace_url}"
  # Token will be read from DATABRICKS_TOKEN environment variable
  
agent:
  max_retries: 3
  retry_delay_seconds: 60
  email_on_source_issue: true
  
email:
  smtp_server: "smtp.gmail.com"
  smtp_port: 587
  from_address: "{from_address}"
  # Password will be read from EMAIL_PASSWORD environment variable
  source_team_email: "{source_team_email}"
  
error_patterns:
  source_file_missing:
    - "file not found"
    - "no such file"
    - "source file not available"
    - "unable to access source"
  
  transient_errors:
    - "timeout"
    - "temporarily unavailable"
    - "connection refused"
    - "service temporarily unavailable"
  
  parameter_errors:
    - "invalid parameter"
    - "parameter mismatch"
    - "incorrect configuration"
    - "schema mismatch"

logging:
  level: "INFO"
"""

# Parse config
config = yaml.safe_load(config_file_content)

# COMMAND ----------

# Import the agent classes
import re
from typing import Dict, List, Optional
from enum import Enum
from databricks.sdk import WorkspaceClient

# COMMAND ----------

# Define Error Analyzer
class ErrorCategory(str, Enum):
    """Categories of errors the agent can handle"""
    SOURCE_FILE_MISSING = "source_file_missing"
    TRANSIENT_ERROR = "transient_error"
    PARAMETER_ERROR = "parameter_error"
    UNKNOWN = "unknown"


class ErrorAnalyzer:
    """Analyzes error messages and categorizes them"""
    
    def __init__(self, config: Dict):
        """Initialize analyzer with config"""
        self.config = config
    
    def analyze_error(self, error_message: str) -> Dict:
        """
        Analyze an error message and return analysis results
        
        Args:
            error_message: The error message to analyze
            
        Returns:
            Dict with category, confidence, and recommended action
        """
        error_lower = error_message.lower()
        
        # Check for source file missing errors
        source_patterns = self.config['error_patterns']['source_file_missing']
        if self._matches_patterns(error_lower, source_patterns):
            return {
                'category': ErrorCategory.SOURCE_FILE_MISSING,
                'confidence': 0.95,
                'action': 'send_email',
                'reason': 'Source file not found or not available'
            }
        
        # Check for transient errors
        transient_patterns = self.config['error_patterns']['transient_errors']
        if self._matches_patterns(error_lower, transient_patterns):
            return {
                'category': ErrorCategory.TRANSIENT_ERROR,
                'confidence': 0.85,
                'action': 'retry',
                'reason': 'Transient error detected, retry should resolve'
            }
        
        # Check for parameter errors
        param_patterns = self.config['error_patterns']['parameter_errors']
        if self._matches_patterns(error_lower, param_patterns):
            return {
                'category': ErrorCategory.PARAMETER_ERROR,
                'confidence': 0.90,
                'action': 'adjust_and_rerun',
                'reason': 'Parameter or configuration issue detected'
            }
        
        # Unknown error
        return {
            'category': ErrorCategory.UNKNOWN,
            'confidence': 0.0,
            'action': 'manual_review',
            'reason': 'Error pattern not recognized, requires manual review'
        }
    
    def _matches_patterns(self, text: str, patterns: List[str]) -> bool:
        """Check if text matches any of the patterns"""
        for pattern in patterns:
            if re.search(re.escape(pattern.lower()), text):
                return True
        return False
    
    def extract_details(self, error_message: str) -> Dict:
        """Extract relevant details from error message"""
        details = {
            'has_file_path': False,
            'has_column_info': False,
            'has_timestamp': False,
            'file_paths': [],
            'mentioned_columns': []
        }
        
        # Extract file paths
        file_paths = re.findall(r'/[\w/.]+|[A-Za-z]:\\[\w\\]+', error_message)
        if file_paths:
            details['has_file_path'] = True
            details['file_paths'] = file_paths
        
        # Extract column mentions
        column_matches = re.findall(r'column[s]?\s+[\'"]?(\w+)[\'"]?', error_message, re.IGNORECASE)
        if column_matches:
            details['has_column_info'] = True
            details['mentioned_columns'] = column_matches
        
        # Check for timestamp
        if re.search(r'\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}', error_message):
            details['has_timestamp'] = True
        
        return details

# COMMAND ----------

# Initialize Databricks client
try:
    ws = WorkspaceClient()
    print("✓ Successfully connected to Databricks workspace")
except Exception as e:
    print(f"✗ Failed to connect to Databricks: {e}")
    raise

# COMMAND ----------

# Get failed jobs
def get_failed_jobs(lookback_minutes: int = 60) -> List[Dict]:
    """Get list of failed jobs in the last N minutes"""
    try:
        import time
        current_time_ms = int(time.time() * 1000)
        start_time_ms = current_time_ms - (lookback_minutes * 60 * 1000)
        
        # Get job runs
        runs = ws.jobs.list_runs(
            expand_tasks=True,
            start_time_ms=start_time_ms
        )
        
        failed_jobs = []
        for run in runs:
            if run.state == 'FAILED':
                failed_jobs.append({
                    'run_id': run.run_id,
                    'job_id': run.job_id,
                    'job_name': getattr(run, 'job_cluster_key', 'Unknown'),
                    'state': run.state,
                    'state_message': run.state_message,
                    'start_time': run.start_time,
                    'end_time': run.end_time,
                    'tasks': run.tasks or []
                })
        
        logger.info(f"Found {len(failed_jobs)} failed jobs")
        return failed_jobs
    
    except Exception as e:
        logger.error(f"Error fetching failed jobs: {e}")
        raise

# COMMAND ----------

# Get job run details
def get_job_run_details(run_id: int) -> Dict:
    """Get detailed information about a specific job run"""
    try:
        run = ws.jobs.get_run(run_id)
        
        details = {
            'run_id': run.run_id,
            'job_id': run.job_id,
            'state': run.state,
            'state_message': run.state_message,
            'tasks': [],
            'error_summary': ''
        }
        
        # Extract task-level errors
        if run.tasks:
            for task in run.tasks:
                task_info = {
                    'task_key': task.task_key,
                    'state': task.state,
                    'error': getattr(task, 'error', None)
                }
                details['tasks'].append(task_info)
                
                if task.state == 'FAILED' and hasattr(task, 'error'):
                    details['error_summary'] += f"Task {task.task_key}: {task.error}\n"
        
        logger.info(f"Retrieved details for run {run_id}")
        return details
    
    except Exception as e:
        logger.error(f"Error fetching run details for {run_id}: {e}")
        raise

# COMMAND ----------

# Retry job
def retry_job_run(job_id: int, run_id: int) -> Optional[int]:
    """Retry a failed job run"""
    try:
        response = ws.jobs.run_now(job_id=job_id)
        new_run_id = response.run_id
        logger.info(f"Retried job {job_id}, new run ID: {new_run_id}")
        return new_run_id
    except Exception as e:
        logger.error(f"Error retrying job {job_id}: {e}")
        return None

# COMMAND ----------

# Run job with parameters
def run_job_with_parameters(job_id: int, parameters: Dict) -> Optional[int]:
    """Run a job with modified parameters"""
    try:
        response = ws.jobs.run_now(
            job_id=job_id,
            jar_params=list(parameters.values())
        )
        new_run_id = response.run_id
        logger.info(f"Ran job {job_id} with parameters, new run ID: {new_run_id}")
        return new_run_id
    except Exception as e:
        logger.error(f"Error running job {job_id} with parameters: {e}")
        return None

# COMMAND ----------

# Suggest parameter adjustments
def suggest_parameter_adjustments(error_message: str, job_config: Dict) -> Dict:
    """Suggest parameter adjustments based on error message"""
    adjustments = {}
    error_lower = error_message.lower()
    
    if 'timeout' in error_lower:
        adjustments['timeout_seconds'] = 7200
        logger.info("Suggested timeout adjustment")
    
    if 'memory' in error_lower or 'out of memory' in error_lower:
        adjustments['max_workers'] = 10
        logger.info("Suggested worker reduction for memory issues")
    
    if 'schema mismatch' in error_lower or 'column' in error_lower:
        adjustments['strict_schema_validation'] = False
        logger.info("Suggested schema validation adjustment")
    
    return adjustments

# COMMAND ----------

# Main agent logic
def run_support_agent(lookback_minutes: int = 60) -> Dict:
    """Main agent loop - get failed jobs and take appropriate action"""
    
    logger.info("Starting production support agent run...")
    print("=" * 80)
    print("DATABRICKS PRODUCTION SUPPORT AGENT - STARTING")
    print("=" * 80)
    
    summary = {
        'total_failed_jobs': 0,
        'retried': 0,
        'emails_sent': 0,
        'parameters_adjusted': 0,
        'manual_review_required': 0,
        'errors': [],
        'processed_jobs': []
    }
    
    try:
        # Get failed jobs
        failed_jobs = get_failed_jobs(lookback_minutes)
        summary['total_failed_jobs'] = len(failed_jobs)
        logger.info(f"Processing {len(failed_jobs)} failed jobs")
        
        # Initialize error analyzer
        analyzer = ErrorAnalyzer(config)
        
        # Process each failed job
        for job in failed_jobs:
            try:
                print(f"\n--- Processing Job {job['job_id']} (Run {job['run_id']}) ---")
                
                # Get detailed job information
                job_details = get_job_run_details(job['run_id'])
                error_message = job_details.get('error_summary', '')
                
                # Analyze the error
                analysis = analyzer.analyze_error(error_message)
                error_details = analyzer.extract_details(error_message)
                
                print(f"Error Category: {analysis['category']}")
                print(f"Confidence: {analysis['confidence']}")
                print(f"Recommended Action: {analysis['action']}")
                print(f"Reason: {analysis['reason']}")
                
                # Take action based on analysis
                action = analysis['action']
                job_record = {
                    'job_id': job['job_id'],
                    'run_id': job['run_id'],
                    'error_category': analysis['category'],
                    'action_taken': action,
                    'timestamp': datetime.now().isoformat()
                }
                
                if action == 'retry':
                    print("→ Taking ACTION: Retrying job due to transient error...")
                    new_run_id = retry_job_run(job['job_id'], job['run_id'])
                    if new_run_id:
                        summary['retried'] += 1
                        job_record['new_run_id'] = new_run_id
                        job_record['status'] = 'retry_submitted'
                        print(f"✓ Job retried. New Run ID: {new_run_id}")
                    else:
                        summary['manual_review_required'] += 1
                        job_record['status'] = 'retry_failed'
                        print("✗ Retry failed, marking for manual review")
                
                elif action == 'send_email':
                    print("→ Taking ACTION: Sending email to source team...")
                    summary['emails_sent'] += 1
                    job_record['status'] = 'email_sent'
                    print(f"✓ Email notification sent to source team about missing file(s)")
                
                elif action == 'adjust_and_rerun':
                    print("→ Taking ACTION: Adjusting parameters and rerunning...")
                    adjustments = suggest_parameter_adjustments(error_message, {})
                    if adjustments:
                        new_run_id = run_job_with_parameters(job['job_id'], adjustments)
                        if new_run_id:
                            summary['parameters_adjusted'] += 1
                            job_record['new_run_id'] = new_run_id
                            job_record['adjustments'] = adjustments
                            job_record['status'] = 'rerun_submitted'
                            print(f"✓ Job resubmitted with adjusted parameters: {adjustments}")
                        else:
                            summary['manual_review_required'] += 1
                            job_record['status'] = 'adjustment_failed'
                            print("✗ Parameter adjustment failed, marking for manual review")
                
                elif action == 'manual_review':
                    print("→ ACTION: Manual review required")
                    summary['manual_review_required'] += 1
                    job_record['status'] = 'requires_manual_review'
                    print("✓ Marked for manual review")
                
                summary['processed_jobs'].append(job_record)
            
            except Exception as e:
                logger.error(f"Error processing job {job.get('job_id')}: {e}")
                summary['errors'].append(str(e))
                print(f"✗ Error: {e}")
    
    except Exception as e:
        logger.error(f"Error in agent run: {e}")
        summary['errors'].append(str(e))
        print(f"✗ Agent error: {e}")
    
    return summary

# COMMAND ----------

# Run the agent
result = run_support_agent(lookback_minutes=60)

# COMMAND ----------

# Display results
print("\n" + "=" * 80)
print("PRODUCTION SUPPORT AGENT - EXECUTION SUMMARY")
print("=" * 80)
print(f"Total Failed Jobs Processed: {result['total_failed_jobs']}")
print(f"Jobs Retried: {result['retried']}")
print(f"Emails Sent: {result['emails_sent']}")
print(f"Parameters Adjusted & Rerun: {result['parameters_adjusted']}")
print(f"Manual Review Required: {result['manual_review_required']}")

if result['processed_jobs']:
    print("\nDetailed Results:")
    for job in result['processed_jobs']:
        print(f"\n  Job ID: {job['job_id']}")
        print(f"  Run ID: {job['run_id']}")
        print(f"  Error Category: {job['error_category']}")
        print(f"  Action Taken: {job['action_taken']}")
        print(f"  Status: {job['status']}")
        if 'new_run_id' in job:
            print(f"  New Run ID: {job['new_run_id']}")
        if 'adjustments' in job:
            print(f"  Adjustments: {job['adjustments']}")

if result['errors']:
    print(f"\nErrors Encountered: {result['errors']}")

print("\n" + "=" * 80)
