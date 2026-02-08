"""
Test AI Analyzer without Databricks
Run: python test_ai_analyzer.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.ai_analyzer import AIErrorAnalyzer

def test_ai_analyzer():
    """Test AI analyzer availability and fallback"""
    print("\n" + "="*70)
    print("TESTING AI ANALYZER")
    print("="*70)
    
    # Check for API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("\n⚠️  ANTHROPIC_API_KEY not set")
        print("   To test AI features, set: export ANTHROPIC_API_KEY=sk-...")
        print("   Get your key from: https://console.anthropic.com/")
    
    # Initialize analyzer
    analyzer = AIErrorAnalyzer()
    
    print(f"\n✓ AI Analyzer initialized")
    print(f"  Available: {analyzer.available}")
    print(f"  Model: {analyzer.model}")
    
    # Test data
    test_error = "Connection timeout after 30 seconds trying to connect to database"
    test_job = {
        'job_id': 123,
        'job_name': 'daily_etl',
        'run_id': 456
    }
    
    print(f"\n📊 Test Error Message: {test_error}")
    
    # Test analysis
    if analyzer.available:
        print("\n🤖 Using AI Analysis...")
        result = analyzer.analyze_error_with_ai(test_error, test_job)
    else:
        print("\n📋 Using Fallback (Rule-Based) Analysis...")
        result = analyzer._fallback_analysis(test_error)
    
    print(f"\nAnalysis Result:")
    print(f"  Category: {result.get('category')}")
    print(f"  Action: {result.get('action')}")
    print(f"  Confidence: {result.get('confidence')}")
    if result.get('reasoning'):
        print(f"  Reasoning: {result.get('reasoning')}")
    if result.get('suggested_parameters'):
        print(f"  Suggested Parameters: {result.get('suggested_parameters')}")

if __name__ == '__main__':
    test_ai_analyzer()
