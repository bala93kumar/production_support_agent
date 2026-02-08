"""
Databricks Client Module
Handles interaction with Databricks API to get job information and run jobs.
"""

import os
from typing import Dict, List, Optional
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import jobs, iam
import logging


logger = logging.getLogger(__name__)


class DatabricksClient:
    """Client for Databricks API operations"""
    
    def __init__(self):
        """Initialize Databricks client"""
        self.client = WorkspaceClient(
            host=os.getenv('DATABRICKS_HOST'),
            token=os.getenv('DATABRICKS_TOKEN')
        )
    
    def get_failed_jobs(self, lookback_minutes: int = 60) -> List[Dict]:
        """
        Get list of failed jobs in the last N minutes
        
        Args:
            lookback_minutes: Minutes to look back for failed jobs
            
        Returns:
            List of failed job information
        """
        try:
            # Query for failed runs
            import time
            current_time_ms = int(time.time() * 1000)
            start_time_ms = current_time_ms - (lookback_minutes * 60 * 1000)
            
            # Get job runs
            runs = self.client.jobs.list_runs(
                expand_tasks=True,
                start_time_ms=start_time_ms
            )
            
            failed_jobs = []
            for run in runs:
                if run.state == 'FAILED':
                    failed_jobs.append({
                        'run_id': run.run_id,
                        'job_id': run.job_id,
                        'job_name': run.job_cluster_key or 'Unknown',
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
    
    def get_job_run_details(self, run_id: int) -> Dict:
        """
        Get detailed information about a specific job run
        
        Args:
            run_id: The run ID to get details for
            
        Returns:
            Dict with detailed run information including errors
        """
        try:
            run = self.client.jobs.get_run(run_id)
            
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
    
    def retry_job_run(self, job_id: int, run_id: int) -> Optional[int]:
        """
        Retry a failed job run
        
        Args:
            job_id: The job ID
            run_id: The run ID to retry
            
        Returns:
            New run ID if successful, None otherwise
        """
        try:
            response = self.client.jobs.run_now(job_id=job_id)
            new_run_id = response.run_id
            logger.info(f"Retried job {job_id}, new run ID: {new_run_id}")
            return new_run_id
        except Exception as e:
            logger.error(f"Error retrying job {job_id}: {e}")
            return None
    
    def run_job_with_parameters(self, job_id: int, parameters: Dict) -> Optional[int]:
        """
        Run a job with modified parameters
        
        Args:
            job_id: The job ID to run
            parameters: Dict of parameters to pass to the job
            
        Returns:
            New run ID if successful, None otherwise
        """
        try:
            response = self.client.jobs.run_now(
                job_id=job_id,
                jar_params=list(parameters.values())  # Adjust based on your job type
            )
            new_run_id = response.run_id
            logger.info(f"Ran job {job_id} with parameters, new run ID: {new_run_id}")
            return new_run_id
        except Exception as e:
            logger.error(f"Error running job {job_id} with parameters: {e}")
            return None
    
    def get_job_config(self, job_id: int) -> Dict:
        """
        Get the configuration of a job
        
        Args:
            job_id: The job ID
            
        Returns:
            Job configuration
        """
        try:
            job = self.client.jobs.get(job_id=job_id)
            return {
                'job_id': job.job_id,
                'job_name': job.settings.name if job.settings else 'Unknown',
                'tasks': job.settings.tasks if job.settings else [],
                'parameters': job.settings.parameters if job.settings else {}
            }
        except Exception as e:
            logger.error(f"Error fetching job config for {job_id}: {e}")
            raise
