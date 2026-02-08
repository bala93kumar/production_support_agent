"""
Test AI Agent without Databricks
Uses mocked components to simulate the full agent flow
Run: python test_ai_agent.py
"""

import sys
from pathlib import Path
import yaml
import logging

sys.path.insert(0, str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Monkey-patch Databricks with mock
from src.mock_databricks import MockDatabricksClient
from src.ai_analyzer import AIErrorAnalyzer
from src.email_handler import EmailHandler
from src.error_analyzer import ErrorAnalyzer


def test_ai_agent_components():
    """Test individual components"""
    print("\n" + "="*70)
    print("TESTING AI AGENT COMPONENTS")
    print("="*70)
    
    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # 1. Error Analyzer (Rule-based)
    print("\n1️⃣  RULE-BASED ERROR ANALYZER")
    error_analyzer = ErrorAnalyzer('config/config.yaml')
    test_error = "Connection timeout after 30 seconds"
    analysis = error_analyzer.analyze_error(test_error)
    print(f"   Error: {test_error}")
    print(f"   Category: {analysis['category']}")
    print(f"   Action: {analysis['action']} ✓")
    
    # 2. AI Error Analyzer
    print("\n2️⃣  AI-POWERED ERROR ANALYZER")
    ai_analyzer = AIErrorAnalyzer()
    print(f"   AI Available: {ai_analyzer.available}")
    if ai_analyzer.available:
        print(f"   Model: {ai_analyzer.model}")
        ai_analysis = ai_analyzer.analyze_error_with_ai(test_error, {})
        print(f"   AI Analysis: {ai_analysis.get('category')} ✓")
    else:
        print(f"   Falling back to rule-based analysis")
    
    # 3. Email Handler
    print("\n3️⃣  EMAIL HANDLER")
    email_handler = EmailHandler(config)
    print(f"   SMTP Configured: {bool(email_handler.smtp_server)}")
    print(f"   From: {email_handler.from_address} ✓")
    
    # 4. Mock Databricks Client
    print("\n4️⃣  MOCK DATABRICKS CLIENT")
    db_client = MockDatabricksClient()
    failed_jobs = db_client.get_failed_jobs(60)
    print(f"   Mock Failed Jobs: {len(failed_jobs)}")
    for job in failed_jobs:
        print(f"     - Job {job['job_id']}: {job['error_message']}")
    print(f"   ✓")


def test_agent_flow():
    """Simulate full agent flow"""
    print("\n" + "="*70)
    print("TESTING FULL AGENT FLOW")
    print("="*70)
    
    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize components with mocks
    error_analyzer = ErrorAnalyzer('config/config.yaml')
    ai_analyzer = AIErrorAnalyzer()
    db_client = MockDatabricksClient()
    email_handler = EmailHandler(config)
    
    # Simulate agent flow
    failed_jobs = db_client.get_failed_jobs(60)
    
    print(f"\n📊 Processing {len(failed_jobs)} failed jobs:\n")
    
    summary = {
        'analyzed': 0,
        'would_retry': 0,
        'would_alert': 0,
        'would_adjust': 0,
        'needs_review': 0
    }
    
    for job in failed_jobs:
        error = job['error_message']
        job_id = job['job_id']
        
        print(f"  Job {job_id}: {error}")
        
        # Try AI analysis first
        if ai_analyzer.available:
            analysis = ai_analyzer.analyze_error_with_ai(error, job)
            source = "AI"
        else:
            analysis = error_analyzer.analyze_error(error)
            source = "Rules"
        
        action = analysis['action']
        category = analysis['category']
        
        print(f"    → Category: {category} ({source})")
        print(f"    → Action: {action}")
        
        summary['analyzed'] += 1
        
        if action == 'retry':
            print(f"    → WOULD AUTO-RETRY this job")
            summary['would_retry'] += 1
        elif action == 'send_email':
            print(f"    → WOULD ALERT source team")
            summary['would_alert'] += 1
        elif action == 'adjust_and_rerun':
            print(f"    → WOULD ADJUST PARAMETERS and rerun")
            summary['would_adjust'] += 1
        elif action == 'manual_review':
            print(f"    → NEEDS MANUAL REVIEW")
            summary['needs_review'] += 1
        
        print()
    
    # Print summary
    print("="*70)
    print("SIMULATION SUMMARY")
    print("="*70)
    print(f"Total Analyzed: {summary['analyzed']}")
    print(f"Would Auto-Retry: {summary['would_retry']}")
    print(f"Would Alert Teams: {summary['would_alert']}")
    print(f"Would Adjust & Rerun: {summary['would_adjust']}")
    print(f"Need Manual Review: {summary['needs_review']}")


def print_debugging_tips():
    """Print debugging tips"""
    print("\n" + "="*70)
    print("🐛 DEBUGGING TIPS")
    print("="*70)
    
    tips = """
    1. SET BREAKPOINTS IN VS CODE:
       - Click line number to set red breakpoint
       - Or add: import pdb; pdb.set_trace()
       - Then: Press F5 to start debugging
    
    2. WATCH VARIABLES:
       - Right-click variable → "Add to Watch"
       - View in Debug panel (left sidebar)
    
    3. STEP THROUGH CODE:
       - F10: Step over (next line)
       - F11: Step into (enter function)
       - Shift+F11: Step out (exit function)
       - Continue (F5): Resume to next breakpoint
    
    4. COMMON ISSUES TO CHECK:
       - ANTHROPIC_API_KEY: Set env var if using AI
       - SMTP Config: Check config/config.yaml for email settings
       - File paths: Ensure config/config.yaml exists
    
    5. RUN INDIVIDUAL TESTS:
       .\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
    
    6. ENABLE DETAILED LOGGING:
       - Set logging level to DEBUG in config/config.yaml
       - Check logs for detailed error traces
    """
    print(tips)


if __name__ == '__main__':
    test_ai_agent_components()
    test_agent_flow()
    print_debugging_tips()
