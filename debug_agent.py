"""
Debug script for testing the Production Support Agent without Databricks
Run with: python debug_agent.py
"""

import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

# Configure detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Monkey-patch the Databricks client with mock
print("=" * 70)
print("DEBUG MODE: Using MOCK Databricks client")
print("=" * 70)

from src.mock_databricks import MockDatabricksClient
from src.error_analyzer import ErrorAnalyzer, ErrorCategory
from src.email_handler import EmailHandler
import yaml


def debug_error_analysis():
    """Test error analysis with various error types"""
    print("\n" + "=" * 70)
    print("PHASE 1: Testing Error Analysis")
    print("=" * 70)
    
    analyzer = ErrorAnalyzer('config/config.yaml')
    
    test_cases = [
        ("File not found", "Error: file not found at /data/input.csv"),
        ("Transient error", "Connection timeout after 30 seconds"),
        ("Parameter error", "Invalid parameter: schema mismatch in column mapping"),
        ("Unknown error", "Something weird happened that we don't recognize"),
    ]
    
    for name, error_msg in test_cases:
        print(f"\n  Testing: {name}")
        print(f"  Error: {error_msg}")
        analysis = analyzer.analyze_error(error_msg)
        print(f"  Category: {analysis['category']}")
        print(f"  Action: {analysis['action']}")
        print(f"  Confidence: {analysis['confidence']}")
        print(f"  Reason: {analysis['reason']}")


def debug_mock_jobs():
    """Test mock Databricks client"""
    print("\n" + "=" * 70)
    print("PHASE 2: Testing Mock Databricks Client")
    print("=" * 70)
    
    client = MockDatabricksClient()
    failed_jobs = client.get_failed_jobs(lookback_minutes=60)
    
    print(f"\n  Found {len(failed_jobs)} mock failed jobs:")
    for job in failed_jobs:
        print(f"\n    Job ID: {job['job_id']}")
        print(f"    Run ID: {job['run_id']}")
        print(f"    Error: {job['error_message']}")
        print(f"    State: {job['state']}")


def debug_agent_flow():
    """Test the agent flow with mock data"""
    print("\n" + "=" * 70)
    print("PHASE 3: Testing Agent Flow")
    print("=" * 70)
    
    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize components
    error_analyzer = ErrorAnalyzer('config/config.yaml')
    databricks_client = MockDatabricksClient()
    email_handler = EmailHandler(config)
    
    print("\n  Running agent logic flow:")
    
    # Get failed jobs
    failed_jobs = databricks_client.get_failed_jobs(60)
    print(f"\n  1. Retrieved {len(failed_jobs)} failed jobs")
    
    # Analyze each job
    for job in failed_jobs:
        print(f"\n  2. Analyzing job {job['job_id']}:")
        print(f"     Error: {job['error_message']}")
        
        analysis = error_analyzer.analyze_error(job['error_message'])
        print(f"     → Category: {analysis['category']}")
        print(f"     → Recommended Action: {analysis['action']}")
        
        # Simulate action based on category
        if analysis['category'] == ErrorCategory.SOURCE_FILE_MISSING:
            print(f"     → WOULD SEND EMAIL about missing source file")
        elif analysis['category'] == ErrorCategory.TRANSIENT_ERROR:
            print(f"     → WOULD RETRY job automatically")
        elif analysis['category'] == ErrorCategory.PARAMETER_ERROR:
            print(f"     → WOULD ADJUST PARAMETERS and rerun")
        elif analysis['category'] == ErrorCategory.UNKNOWN:
            print(f"     → WOULD ESCALATE for manual review")


def debug_breakpoints():
    """Show how to add breakpoints for vs code debugging"""
    print("\n" + "=" * 70)
    print("DEBUGGING TIPS")
    print("=" * 70)
    
    tips = """
    
    1. ADD BREAKPOINTS FOR VS CODE DEBUGGING:
       - Click on the line number in VS Code to set a breakpoint
       - Or add this line in code: import pdb; pdb.set_trace()
       - Then run: python debug_agent.py
    
    2. USE F5 TO DEBUG IN VS CODE:
       - Press F5 or go to Run > Start Debugging
       - Select 'Python' as the debug environment
       - Set breakpoints before running
    
    3. WATCH VARIABLES:
       - Right-click variable → "Add to Watch"
       - View values in Debug sidebar
    
    4. RUN INDIVIDUAL TESTS:
       - python -m pytest tests/test_error_analyzer.py::TestErrorAnalyzer::test_source_file_missing_detection -v
    
    5. RUN WITH VERBOSE LOGGING:
       - Set logging.basicConfig(level=logging.DEBUG) in this file
    """
    print(tips)


def main():
    """Run all debug phases"""
    logger.info("Starting Production Support Agent Debug")
    
    try:
        debug_error_analysis()
        debug_mock_jobs()
        debug_agent_flow()
        debug_breakpoints()
        
        print("\n" + "=" * 70)
        print("✓ Debug flow completed successfully!")
        print("=" * 70)
        
    except Exception as e:
        logger.error(f"Error during debug: {e}", exc_info=True)
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
