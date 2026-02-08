"""
AI-Enhanced Production Support Agent
Uses Claude AI for intelligent error analysis and decision-making
"""

import logging
from typing import Dict
import yaml
from src.ai_analyzer import HybridErrorAnalyzer
from src.databricks_client import DatabricksClient
from src.email_handler import EmailHandler

logger = logging.getLogger(__name__)


class AIProductionSupportAgent:
    """
    Production support agent enhanced with AI capabilities
    Makes intelligent decisions using both rules and AI models
    """
    
    def __init__(self, config_path: str):
        """
        Initialize the AI-enhanced support agent
        
        Args:
            config_path: Path to config.yaml file
        """
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Use hybrid analyzer (rules + AI)
        self.error_analyzer = HybridErrorAnalyzer(self.config)
        self.databricks_client = DatabricksClient()
        self.email_handler = EmailHandler(self.config)
        
        self.max_retries = self.config['agent']['max_retries']
        self.retry_delay = self.config['agent']['retry_delay_seconds']
    
    def run_agent(self, lookback_minutes: int = 60) -> Dict:
        """
        Main agent loop with AI-powered decision making
        
        Args:
            lookback_minutes: Minutes to look back for failed jobs
            
        Returns:
            Summary of actions taken
        """
        logger.info("Starting AI-enhanced production support agent run...")
        
        summary = {
            'total_failed_jobs': 0,
            'retried': 0,
            'emails_sent': 0,
            'parameters_adjusted': 0,
            'manual_review_required': 0,
            'errors': [],
            'analysis_methods': {'rule_based': 0, 'ai_powered': 0}
        }
        
        try:
            # Get failed jobs
            failed_jobs = self.databricks_client.get_failed_jobs(lookback_minutes)
            summary['total_failed_jobs'] = len(failed_jobs)
            logger.info(f"Processing {len(failed_jobs)} failed jobs")
            
            # Process each failed job with AI analysis
            for job in failed_jobs:
                try:
                    self._process_failed_job_with_ai(job, summary)
                except Exception as e:
                    logger.error(f"Error processing job {job.get('job_id')}: {e}")
                    summary['errors'].append(str(e))
        
        except Exception as e:
            logger.error(f"Error in agent run: {e}")
            summary['errors'].append(str(e))
        
        logger.info(f"Agent run completed. Summary: {summary}")
        return summary
    
    def _process_failed_job_with_ai(self, job: Dict, summary: Dict) -> None:
        """
        Process a single failed job using AI-powered analysis
        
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
        
        # Use AI-powered analysis
        analysis = self.error_analyzer.analyze(error_message, job)
        method = analysis.get('method', 'rule_based')
        
        # Track analysis method used
        if method == 'ai_powered':
            summary['analysis_methods']['ai_powered'] += 1
        else:
            summary['analysis_methods']['rule_based'] += 1
        
        logger.info(f"AI Analysis for job {job_id}: {analysis['category']} "
                   f"(confidence: {analysis['confidence']}, method: {method})")
        
        # Take action based on AI analysis
        action = analysis['action']
        
        if action == 'retry':
            self._handle_retry(job, job_id, error_message, analysis, summary)
        
        elif action == 'send_email':
            self._handle_source_file_missing(job, error_message, analysis, summary)
        
        elif action == 'adjust_and_rerun':
            self._handle_parameter_adjustment(job, job_id, error_message, analysis, summary)
        
        elif action == 'manual_review':
            logger.warning(f"Manual review required for job {job_id}")
            logger.info(f"AI Reasoning: {analysis.get('reasoning', 'Unknown')}")
            summary['manual_review_required'] += 1
    
    def _handle_retry(self, job: Dict, job_id: int, error_message: str, 
                     analysis: Dict, summary: Dict) -> None:
        """Handle transient errors by retrying the job"""
        logger.info(f"AI Decision: Retrying job {job_id} (confidence: {analysis['confidence']})")
        logger.info(f"Root Cause: {analysis.get('root_cause', 'Transient error')}")
        logger.info(f"Recommended Fix: {analysis.get('recommended_fix', 'Automatic retry')}")
        
        new_run_id = self.databricks_client.retry_job_run(job_id, job['run_id'])
        
        if new_run_id:
            summary['retried'] += 1
            logger.info(f"Job {job_id} retried with new run ID {new_run_id}")
    
    def _handle_source_file_missing(self, job: Dict, error_message: str, 
                                   analysis: Dict, summary: Dict) -> None:
        """Handle source file missing errors"""
        logger.info(f"AI Decision: Alert source team (confidence: {analysis['confidence']})")
        logger.info(f"AI Reasoning: {analysis.get('reasoning', '')}")
        
        email_sent = self.email_handler.send_source_file_missing_alert(
            job,
            {
                'reason': analysis.get('root_cause', 'Source file not found'),
                'error_message': error_message,
                'ai_recommendation': analysis.get('recommended_fix', 'Check file availability')
            }
        )
        
        if email_sent:
            summary['emails_sent'] += 1
            logger.info(f"Source file alert sent for job {job_id}")
    
    def _handle_parameter_adjustment(self, job: Dict, job_id: int, 
                                    error_message: str, analysis: Dict, summary: Dict) -> None:
        """Handle parameter/configuration errors"""
        logger.info(f"AI Decision: Adjust parameters and rerun (confidence: {analysis['confidence']})")
        logger.info(f"Root Cause: {analysis.get('root_cause', 'Parameter issue')}")
        logger.info(f"Recommended Fix: {analysis.get('recommended_fix', 'Adjust parameters')}")
        
        # Get suggested adjustments from AI
        job_config = self.databricks_client.get_job_config(job_id)
        adjustments = analysis.get('suggested_parameters', {})
        
        if adjustments or analysis.get('recommended_fix'):
            logger.info(f"AI Suggested Adjustments: {adjustments}")
            
            # Run job with adjusted parameters
            new_run_id = self.databricks_client.run_job_with_parameters(job_id, adjustments)
            
            if new_run_id:
                summary['parameters_adjusted'] += 1
                logger.info(f"Job {job_id} rerun with adjusted parameters. New run ID: {new_run_id}")
            else:
                logger.error(f"Failed to rerun job {job_id} with adjusted parameters")
                summary['manual_review_required'] += 1
        else:
            logger.warning(f"Could not determine parameter adjustments for job {job_id}")
            summary['manual_review_required'] += 1


def main():
    """Main entry point with AI-powered agent"""
    config_path = 'config/config.yaml'
    
    print("\n" + "="*80)
    print("AI-ENHANCED PRODUCTION SUPPORT AGENT")
    print("="*80 + "\n")
    
    agent = AIProductionSupportAgent(config_path)
    summary = agent.run_agent(lookback_minutes=60)
    
    print("\n" + "="*60)
    print("EXECUTION SUMMARY")
    print("="*60)
    print(f"Total Failed Jobs Processed: {summary['total_failed_jobs']}")
    print(f"Jobs Retried: {summary['retried']}")
    print(f"Emails Sent: {summary['emails_sent']}")
    print(f"Parameters Adjusted & Rerun: {summary['parameters_adjusted']}")
    print(f"Manual Review Required: {summary['manual_review_required']}")
    print(f"\nAnalysis Methods Used:")
    print(f"  Rule-Based Analysis: {summary['analysis_methods']['rule_based']}")
    print(f"  AI-Powered Analysis: {summary['analysis_methods']['ai_powered']}")
    if summary['errors']:
        print(f"Errors: {summary['errors']}")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
