"""
Email Handler Module
Handles sending notifications about failed jobs to relevant teams.
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List
import logging


logger = logging.getLogger(__name__)


class EmailHandler:
    """Handles email notifications"""
    
    def __init__(self, config: Dict):
        """Initialize email handler with config"""
        self.config = config
        self.smtp_server = config['email']['smtp_server']
        self.smtp_port = config['email']['smtp_port']
        self.from_address = config['email']['from_address']
        self.source_team_email = config['email']['source_team_email']
    
    def send_source_file_missing_alert(self, job_info: Dict, error_details: Dict) -> bool:
        """
        Send email alert to source team about missing source files
        
        Args:
            job_info: Information about the failed job
            error_details: Details about the error
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            subject = f"ALERT: Missing Source File - Job {job_info.get('job_id', 'Unknown')}"
            
            body = f"""
Dear Source Team,

A production job has failed due to missing source files.

Job Details:
- Job ID: {job_info.get('job_id')}
- Job Name: {job_info.get('job_name')}
- Run ID: {job_info.get('run_id')}
- Error: {error_details.get('reason')}

Error Message:
{error_details.get('error_message', 'N/A')}

File Paths Mentioned:
{', '.join(error_details.get('file_paths', ['N/A']))}

Action Required:
Please verify that the expected source files are available and properly configured.

Timestamp: {job_info.get('end_time')}

Regards,
Databricks Production Support Agent
"""
            
            return self._send_email(
                to_addresses=[self.source_team_email],
                subject=subject,
                body=body
            )
        
        except Exception as e:
            logger.error(f"Error sending source file missing alert: {e}")
            return False
    
    def send_job_retry_notification(self, job_info: Dict, original_error: str, new_run_id: int) -> bool:
        """
        Send notification about job retry attempt
        
        Args:
            job_info: Information about the job
            original_error: The original error that triggered retry
            new_run_id: The new run ID after retry
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            subject = f"JOB RETRY: {job_info.get('job_name', 'Unknown')} (Run {new_run_id})"
            
            body = f"""
Production Job Retry Initiated

Original Job:
- Job ID: {job_info.get('job_id')}
- Job Name: {job_info.get('job_name')}
- Original Run ID: {job_info.get('run_id')}

Retry Details:
- New Run ID: {new_run_id}
- Reason: Transient error detected, automatic retry initiated
- Original Error: {original_error}

Status: Job has been automatically resubmitted.
A follow-up notification will be sent once the retry completes.

Regards,
Databricks Production Support Agent
"""
            
            return self._send_email(
                to_addresses=[self.config['email'].get('ops_team_email', self.from_address)],
                subject=subject,
                body=body
            )
        
        except Exception as e:
            logger.error(f"Error sending retry notification: {e}")
            return False
    
    def send_parameter_adjustment_notification(self, job_info: Dict, adjustments: Dict, new_run_id: int) -> bool:
        """
        Send notification about parameter adjustment and job rerun
        
        Args:
            job_info: Information about the job
            adjustments: Dict of parameters that were adjusted
            new_run_id: The new run ID after parameter adjustment
            
        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            subject = f"JOB RERUN WITH ADJUSTED PARAMETERS: {job_info.get('job_name', 'Unknown')}"
            
            adjustments_text = "\n".join([
                f"  - {key}: {value}" for key, value in adjustments.items()
            ])
            
            body = f"""
Production Job Rerun with Parameter Adjustments

Job Details:
- Job ID: {job_info.get('job_id')}
- Job Name: {job_info.get('job_name')}
- Original Run ID: {job_info.get('run_id')}
- New Run ID: {new_run_id}

Adjusted Parameters:
{adjustments_text}

Reason: Parameter/configuration issue was detected and corrected.

Status: Job has been resubmitted with adjusted parameters.
A follow-up notification will be sent once execution completes.

Regards,
Databricks Production Support Agent
"""
            
            return self._send_email(
                to_addresses=[self.config['email'].get('ops_team_email', self.from_address)],
                subject=subject,
                body=body
            )
        
        except Exception as e:
            logger.error(f"Error sending parameter adjustment notification: {e}")
            return False
    
    def _send_email(self, to_addresses: List[str], subject: str, body: str) -> bool:
        """
        Internal method to send email
        
        Args:
            to_addresses: List of recipient email addresses
            subject: Email subject
            body: Email body
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.from_address
            msg['To'] = ', '.join(to_addresses)
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            password = os.getenv('EMAIL_PASSWORD')
            if not password:
                logger.warning("EMAIL_PASSWORD not set, skipping email send")
                return False
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.from_address, password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {', '.join(to_addresses)}")
            return True
        
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
