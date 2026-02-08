"""
Test Email Handler without Databricks
Run: python test_email_handler.py
"""

import sys
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from src.email_handler import EmailHandler

def test_email_handler():
    """Test email handler configuration"""
    print("\n" + "="*70)
    print("TESTING EMAIL HANDLER")
    print("="*70)
    
    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Check SMTP config
    smtp_config = config.get('email', {})
    print(f"\n📧 Email Configuration:")
    print(f"  SMTP Server: {smtp_config.get('smtp_server')}")
    print(f"  SMTP Port: {smtp_config.get('smtp_port')}")
    print(f"  From Address: {smtp_config.get('from_address')}")
    print(f"  Source Team Email: {smtp_config.get('source_team_email')}")
    
    # Validate
    required_keys = ['smtp_server', 'smtp_port', 'from_address', 'source_team_email']
    missing = [k for k in required_keys if not smtp_config.get(k)]
    
    if missing:
        print(f"\n⚠️  Missing config keys: {missing}")
        print("   Update config/config.yaml with valid SMTP settings")
    else:
        print(f"\n✓ Email configuration is complete")
    
    # Initialize handler
    try:
        handler = EmailHandler(config)
        print(f"\n✓ EmailHandler initialized successfully")
        
        # Test with mock data (don't actually send)
        test_job = {
            'job_id': 123,
            'job_name': 'daily_etl',
            'run_id': 456
        }
        
        test_error = {
            'reason': 'Source file not found',
            'error_message': 'File /data/input.csv not found',
            'file_paths': ['/data/input.csv', '/data/backup.csv']
        }
        
        print(f"\n📋 Mock Email Preview (NOT SENT):")
        print(f"   Would send email to: {handler.source_team_email}")
        print(f"   Subject: ALERT: Missing Source File - Job {test_job['job_id']}")
        print(f"   Job: {test_job['job_name']} (ID: {test_job['job_id']})")
        print(f"   Reason: {test_error['reason']}")
        
    except Exception as e:
        print(f"\n✗ Error initializing EmailHandler: {e}")

if __name__ == '__main__':
    test_email_handler()
