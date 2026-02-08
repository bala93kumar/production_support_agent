"""
Mock Databricks Client for local testing and debugging
Use this instead of the real Databricks client when DATABRICKS_HOST/TOKEN are not set
"""

from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MockWorkspaceClient:
    """Mock Databricks WorkspaceClient for testing"""
    
    def __init__(self):
        self.jobs = MockJobsManager()


class MockJobsManager:
    """Mock jobs manager"""
    
    def list_runs(self, **kwargs):
        """Return mock failed job runs"""
        return [
            {
                'run_id': 1,
                'job_id': 101,
                'state': 'FAILED',
                'state_message': 'Source file /data/input.csv not found',
                'start_time': 1000000000,
                'end_time': 1000003600,
                'tasks': [
                    {
                        'task_key': 'load_data',
                        'state': 'FAILED',
                        'state_message': 'File not found error'
                    }
                ]
            },
            {
                'run_id': 2,
                'job_id': 102,
                'state': 'FAILED',
                'state_message': 'Connection timeout after 30 seconds',
                'start_time': 1000000100,
                'end_time': 1000030100,
                'tasks': [
                    {
                        'task_key': 'api_call',
                        'state': 'FAILED',
                        'state_message': 'Temporarily unavailable'
                    }
                ]
            },
            {
                'run_id': 3,
                'job_id': 103,
                'state': 'FAILED',
                'state_message': 'Invalid parameter: columns mismatch',
                'start_time': 1000000200,
                'end_time': 1000003800,
                'tasks': [
                    {
                        'task_key': 'transform',
                        'state': 'FAILED',
                        'state_message': 'Schema mismatch in column mapping'
                    }
                ]
            }
        ]
    
    def run_now(self, job_id: int, **kwargs):
        """Return mock successful retry run"""
        return {
            'run_id': 999,
            'job_id': job_id,
            'state': 'RUNNING'
        }
    
    def get_run(self, run_id: int):
        """Return mock run status"""
        return {
            'run_id': run_id,
            'state': 'SUCCESS',
            'state_message': 'Run completed successfully'
        }


class MockDatabricksClient:
    """Drop-in replacement for DatabricksClient for testing"""
    
    def __init__(self):
        """Initialize mock client"""
        self.client = MockWorkspaceClient()
        logger.info("Using MOCK Databricks client for local testing")
    
    def get_failed_jobs(self, lookback_minutes: int = 60) -> List[Dict]:
        """Return mock failed jobs"""
        logger.info(f"Getting mock failed jobs from last {lookback_minutes} minutes")
        runs = self.client.jobs.list_runs()
        failed_jobs = []
        for run in runs:
            if run.get('state') == 'FAILED':
                failed_jobs.append({
                    'run_id': run['run_id'],
                    'job_id': run['job_id'],
                    'error_message': run['state_message'],
                    'state': run['state'],
                    'start_time': run['start_time'],
                    'end_time': run['end_time']
                })
        return failed_jobs
    
    def get_job_config(self, job_id: int) -> Dict:
        """Return mock job configuration"""
        return {
            'job_id': job_id,
            'settings': {
                'name': f'Job {job_id}',
                'tasks': [
                    {
                        'task_key': 'main_task',
                        'notebook_task': {
                            'notebook_path': f'/Jobs/job_{job_id}'
                        }
                    }
                ]
            }
        }
    
    def retry_job(self, run_id: int) -> Dict:
        """Simulate job retry"""
        logger.info(f"Retrying job run {run_id}")
        return {
            'run_id': 1000 + run_id,
            'state': 'RUNNING',
            'message': f'Retry of run {run_id} started'
        }
    
    def run_job(self, job_id: int, parameters: Optional[Dict] = None) -> Dict:
        """Simulate job run with parameters"""
        logger.info(f"Running job {job_id} with parameters: {parameters}")
        return {
            'run_id': 2000 + job_id,
            'state': 'RUNNING',
            'message': f'Job {job_id} started with custom parameters'
        }
    
    def wait_for_run(self, run_id: int, timeout_seconds: int = 3600) -> Dict:
        """Simulate waiting for job completion"""
        logger.info(f"Waiting for run {run_id}")
        return {
            'run_id': run_id,
            'state': 'SUCCESS',
            'state_message': 'Run completed successfully (mock)'
        }
