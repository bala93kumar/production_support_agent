"""
Production Support Agent Orchestrator
Main logic for the AI agent that monitors failed jobs and takes remedial action.
"""

import logging
import time
from typing import Dict, List, Optional
import yaml
from src.error_analyzer import ErrorAnalyzer, ErrorCategory
from src.databricks_client import DatabricksClient
from src.email_handler import EmailHandler


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ProductionSupportAgent:
    """
    AI Agent for production support that monitors jobs and takes remedial action
    based on error analysis.
    """
    
    def __init__(self, config_path: str):
        """
        Initialize the support agent
        
        Args:
            config_path: Path to config.yaml file
        """
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.error_analyzer = ErrorAnalyzer(config_path)
        self.databricks_client = DatabricksClient()
        self.email_handler = EmailHandler(self.config)
        
        self.max_retries = self.config['agent']['max_retries']
        self.retry_delay = self.config['agent']['retry_delay_seconds']
    
    def run_agent(self, lookback_minutes: int = 60) -> Dict:
        """
        Main agent loop - get failed jobs and take appropriate action
        
        Args:
            lookback_minutes: Minutes to look back for failed jobs
            
        Returns:
            Summary of actions taken
        """
        logger.info("Starting production support agent run...")
        
        summary = {
            'total_failed_jobs': 0,
            'retried': 0,
            'emails_sent': 0,
            'parameters_adjusted': 0,
            'manual_review_required': 0,
            'errors': []
        }
        
        try:
            # Get failed jobs
            failed_jobs = self.databricks_client.get_failed_jobs(lookback_minutes)
            summary['total_failed_jobs'] = len(failed_jobs)
            logger.info(f"Processing {len(failed_jobs)} failed jobs")
            
            # Process each failed job
            for job in failed_jobs:
                try:
                    self._process_failed_job(job, summary)
                except Exception as e:
                    logger.error(f"Error processing job {job.get('job_id')}: {e}")
                    summary['errors'].append(str(e))
        
        except Exception as e:
            logger.error(f"Error in agent run: {e}")
            summary['errors'].append(str(e))
        
        logger.info(f"Agent run completed. Summary: {summary}")
        return summary
    
    def _process_failed_job(self, job: Dict, summary: Dict) -> None:
        """
        Process a single failed job and take appropriate action
        
        Args:
            job: Job information dict
            summary: Summary dict to update with results
        """
        run_id = job['run_id']
        job_id = job['job_id']
        
        logger.info(f"Processing job {job_id}, run {run_id}")
        
        # Get detailed job information
        job_details = self.databricks_client.get_job_run_details(run_id)
        error_message = job_details.get('error_summary', '')
        
        # Analyze the error
        analysis = self.error_analyzer.analyze_error(error_message)
        error_details = self.error_analyzer.extract_details(error_message)
        
        logger.info(f"Error analysis for job {job_id}: {analysis['category']} "
                   f"(confidence: {analysis['confidence']})")
        
        # Take action based on analysis
        action = analysis['action']
        
        if action == 'retry':
            self._handle_retry(job, job_id, error_message, summary)
        
        elif action == 'send_email':
            self._handle_source_file_missing(job, error_message, error_details, summary)
        
        elif action == 'adjust_and_rerun':
            self._handle_parameter_adjustment(job, job_id, error_message, summary)
        
        elif action == 'manual_review':
            logger.warning(f"Manual review required for job {job_id}")
            summary['manual_review_required'] += 1
    
    def _handle_retry(self, job: Dict, job_id: int, error_message: str, summary: Dict) -> None:
        """Handle transient errors by retrying the job"""
        logger.info(f"Handling retry for job {job_id}")
        
        new_run_id = self.databricks_client.retry_job_run(job_id, job['run_id'])
        
        if new_run_id:
            summary['retried'] += 1
            logger.info(f"Job {job_id} retried with new run ID {new_run_id}")
            
            # Send notification
            job['run_id'] = new_run_id
            email_sent = self.email_handler.send_job_retry_notification(
                job, error_message, new_run_id
            )
            if email_sent:
                summary['emails_sent'] += 1
        else:
            logger.error(f"Failed to retry job {job_id}")
            summary['manual_review_required'] += 1
    
    def _handle_source_file_missing(self, job: Dict, error_message: str, 
                                   error_details: Dict, summary: Dict) -> None:
        """Handle source file missing errors by notifying source team"""
        logger.info(f"Handling source file missing for job {job['job_id']}")
        
        email_sent = self.email_handler.send_source_file_missing_alert(
            job,
            {
                'reason': 'Source file not found',
                'error_message': error_message,
                'file_paths': error_details.get('file_paths', [])
            }
        )
        
        if email_sent:
            summary['emails_sent'] += 1
            logger.info(f"Source file missing alert sent for job {job['job_id']}")
        else:
            logger.error(f"Failed to send source file alert for job {job['job_id']}")
    
    def _handle_parameter_adjustment(self, job: Dict, job_id: int, 
                                    error_message: str, summary: Dict) -> None:
        """Handle parameter/configuration errors by adjusting and rerunning"""
        logger.info(f"Handling parameter adjustment for job {job_id}")
        
        try:
            # Get job configuration
            job_config = self.databricks_client.get_job_config(job_id)
            
            # Suggest parameter adjustments based on error
            adjustments = self._suggest_parameter_adjustments(error_message, job_config)
            
            if adjustments:
                # Run job with adjusted parameters
                new_run_id = self.databricks_client.run_job_with_parameters(
                    job_id, adjustments
                )
                
                if new_run_id:
                    summary['parameters_adjusted'] += 1
                    logger.info(f"Job {job_id} rerun with adjusted parameters. New run ID: {new_run_id}")
                    
                    # Send notification
                    job['run_id'] = new_run_id
                    email_sent = self.email_handler.send_parameter_adjustment_notification(
                        job, adjustments, new_run_id
                    )
                    if email_sent:
                        summary['emails_sent'] += 1
                else:
                    logger.error(f"Failed to rerun job {job_id} with adjusted parameters")
                    summary['manual_review_required'] += 1
            else:
                logger.warning(f"Could not suggest parameter adjustments for job {job_id}")
                summary['manual_review_required'] += 1
        
        except Exception as e:
            logger.error(f"Error handling parameter adjustment for job {job_id}: {e}")
            summary['manual_review_required'] += 1
    
    def _suggest_parameter_adjustments(self, error_message: str, job_config: Dict) -> Dict:
        """
        Suggest parameter adjustments based on error message
        
        Args:
            error_message: The error message
            job_config: The job configuration
            
        Returns:
            Dict of suggested parameter adjustments
        """
        adjustments = {}
        error_lower = error_message.lower()
        
        # Example adjustments based on common errors
        if 'timeout' in error_lower:
            adjustments['timeout_seconds'] = 7200  # Double typical timeout
            logger.info("Suggested timeout adjustment")
        
        if 'memory' in error_lower or 'out of memory' in error_lower:
            adjustments['max_workers'] = 10  # Reduce parallelism
            logger.info("Suggested worker reduction for memory issues")
        
        if 'schema mismatch' in error_lower or 'column' in error_lower:
            adjustments['strict_schema_validation'] = False
            logger.info("Suggested schema validation adjustment")
        
        # Add more logic as needed based on your specific errors
        
        return adjustments


def main():
    """Main entry point"""
    config_path = 'config/config.yaml'
    
    agent = ProductionSupportAgent(config_path)
    summary = agent.run_agent(lookback_minutes=60)
    
    print("\n" + "="*60)
    print("PRODUCTION SUPPORT AGENT - EXECUTION SUMMARY")
    print("="*60)
    print(f"Total Failed Jobs Processed: {summary['total_failed_jobs']}")
    print(f"Jobs Retried: {summary['retried']}")
    print(f"Emails Sent: {summary['emails_sent']}")
    print(f"Parameters Adjusted & Rerun: {summary['parameters_adjusted']}")
    print(f"Manual Review Required: {summary['manual_review_required']}")
    if summary['errors']:
        print(f"Errors: {summary['errors']}")
    print("="*60)


if __name__ == '__main__':
    main()
