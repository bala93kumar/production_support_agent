"""
AI-Powered Error Analysis Module
Uses Azure OpenAI models to intelligently analyze job errors
"""

import os
import json
from typing import Dict, Optional
from enum import Enum
import logging
from azure.openai import AzureOpenAI

logger = logging.getLogger(__name__)


class ErrorCategory(str, Enum):
    """Categories of errors the agent can handle"""
    SOURCE_FILE_MISSING = "source_file_missing"
    TRANSIENT_ERROR = "transient_error"
    PARAMETER_ERROR = "parameter_error"
    UNKNOWN = "unknown"


class AIErrorAnalyzer:
    """
    AI-powered error analyzer using Azure OpenAI
    Provides intelligent error classification and recommendation
    """
    
    def __init__(self, deployment_name: str = "gpt-4-turbo", max_retries: int = 2):
        """
        Initialize AI analyzer
        
        Args:
            deployment_name: Azure OpenAI deployment name
            max_retries: Max retries for API calls
        """
        self.deployment_name = deployment_name
        self.max_retries = max_retries
        
        # Initialize Azure OpenAI client
        try:
            self.client = AzureOpenAI(
                api_key=os.getenv('AZURE_OPENAI_API_KEY'),
                api_version=os.getenv('AZURE_OPENAI_API_VERSION', '2024-05-01-preview'),
                azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT')
            )
            self.available = True
            logger.info(f"AI Analyzer initialized with Azure OpenAI deployment: {deployment_name}")
        except ImportError:
            logger.warning("Azure OpenAI library not installed, AI analysis disabled")
            self.available = False
        except Exception as e:
            logger.warning(f"Failed to initialize Azure OpenAI client: {e}")
            self.available = False
    
    def analyze_error_with_ai(self, error_message: str, job_info: Dict) -> Dict:
        """
        Use AI to analyze an error message and provide intelligent recommendations
        
        Args:
            error_message: The error message to analyze
            job_info: Information about the failed job
            
        Returns:
            Dict with AI analysis results including category, action, and reasoning
        """
        if not self.available:
            logger.warning("AI analyzer not available, falling back to rules")
            return self._fallback_analysis(error_message)
        
        try:
            # Create prompt for Azure OpenAI
            prompt = self._create_analysis_prompt(error_message, job_info)
            
            # Call Azure OpenAI API
            response = self.client.chat.completions.create(
                deployment_id=self.deployment_name,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=1024,
                temperature=0.7
            )
            
            # Parse response
            ai_analysis = self._parse_ai_response(response.choices[0].message.content)
            logger.info(f"AI Analysis completed: {ai_analysis['category']}")
            
            return ai_analysis
        
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return self._fallback_analysis(error_message)
    
    def _create_analysis_prompt(self, error_message: str, job_info: Dict) -> str:
        """
        Create a detailed prompt for Azure OpenAI to analyze the error
        
        Args:
            error_message: The error message
            job_info: Job information
            
        Returns:
            Formatted prompt for Azure OpenAI
        """
        return f"""You are an expert Databricks production support engineer. Analyze this job failure and provide recommendations.

JOB INFORMATION:
- Job ID: {job_info.get('job_id', 'Unknown')}
- Job Name: {job_info.get('job_name', 'Unknown')}
- Run ID: {job_info.get('run_id', 'Unknown')}

ERROR MESSAGE:
{error_message}

Please analyze this error and provide your response in JSON format with the following structure:
{{
    "category": "source_file_missing|transient_error|parameter_error|unknown",
    "confidence": 0.0-1.0,
    "action": "retry|send_email|adjust_and_rerun|manual_review",
    "reasoning": "Detailed explanation of your analysis",
    "root_cause": "What caused this error",
    "recommended_fix": "How to fix this issue",
    "severity": "critical|high|medium|low",
    "suggested_parameters": {{}},
    "requires_human_review": true/false,
    "additional_context": "Any other relevant information"
}}

Focus on:
1. Identifying the true root cause
2. Recommending the most appropriate action
3. Suggesting specific parameter adjustments if needed
4. Identifying patterns that might repeat

Respond ONLY with valid JSON, no additional text."""
    
    def _parse_ai_response(self, response_text: str) -> Dict:
        """
        Parse the AI response JSON
        
        Args:
            response_text: Raw response from Azure OpenAI
            
        Returns:
            Parsed analysis dictionary
        """
        try:
            # Extract JSON from response (in case there's extra text)
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                analysis = json.loads(json_str)
                
                # Ensure required fields
                required_fields = ['category', 'confidence', 'action', 'reasoning']
                for field in required_fields:
                    if field not in analysis:
                        logger.warning(f"Missing field in AI response: {field}")
                        analysis[field] = 'unknown' if field == 'category' else None
                
                return analysis
            else:
                logger.warning("Could not extract JSON from AI response")
                return self._fallback_analysis("")
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response JSON: {e}")
            return self._fallback_analysis("")
    
    def _fallback_analysis(self, error_message: str) -> Dict:
        """
        Fallback analysis when AI is not available
        Uses rule-based pattern matching
        
        Args:
            error_message: The error message
            
        Returns:
            Basic analysis result
        """
        error_lower = error_message.lower()
        
        if any(x in error_lower for x in ['file not found', 'no such file']):
            return {
                'category': 'source_file_missing',
                'confidence': 0.8,
                'action': 'send_email',
                'reasoning': 'Pattern matched: source file not found'
            }
        elif any(x in error_lower for x in ['timeout', 'connection']):
            return {
                'category': 'transient_error',
                'confidence': 0.8,
                'action': 'retry',
                'reasoning': 'Pattern matched: transient connection issue'
            }
        else:
            return {
                'category': 'unknown',
                'confidence': 0.0,
                'action': 'manual_review',
                'reasoning': 'No pattern matched, requires manual review'
            }
    
    def learn_from_feedback(self, error_id: str, actual_category: str, 
                           ai_prediction: str, was_correct: bool) -> None:
        """
        Learn from feedback on AI predictions
        (For future enhancement with fine-tuning)
        
        Args:
            error_id: ID of the error
            actual_category: Actual error category (ground truth)
            ai_prediction: What AI predicted
            was_correct: Whether AI prediction was correct
        """
        feedback_log = {
            'error_id': error_id,
            'actual_category': actual_category,
            'ai_prediction': ai_prediction,
            'was_correct': was_correct,
            'timestamp': str(__import__('datetime').datetime.now())
        }
        
        logger.info(f"Feedback recorded: {feedback_log}")
        # In production, save to database for model retraining
    
    def get_ai_recommendations(self, error_message: str, job_config: Dict) -> Dict:
        """
        Get comprehensive AI recommendations for error remediation
        
        Args:
            error_message: The error message
            job_config: Job configuration
            
        Returns:
            Detailed recommendations from AI
        """
        if not self.available:
            return {}
        
        try:
            prompt = f"""Given this Databricks job error and configuration, provide specific remediation recommendations.

ERROR: {error_message}

JOB CONFIG:
{json.dumps(job_config, indent=2)}

Provide JSON with:
{{
    "parameter_adjustments": {{}},
    "spark_config_changes": {{}},
    "data_validation_checks": [],
    "monitoring_recommendations": [],
    "prevention_steps": []
}}"""
            
            response = self.client.chat.completions.create(
                deployment_id=self.deployment_name,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1024,
                temperature=0.7
            )
            
            # Parse and return recommendations
            import re
            json_match = re.search(r'\{.*\}', response.choices[0].message.content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {}
        
        except Exception as e:
            logger.error(f"Error getting AI recommendations: {e}")
            return {}


class HybridErrorAnalyzer:
    """
    Hybrid analyzer combining rule-based and AI-powered analysis
    Uses rules as fast path, AI for complex cases
    """
    
    def __init__(self, config: Dict):
        """Initialize hybrid analyzer"""
        self.config = config
        self.ai_analyzer = AIErrorAnalyzer()
        self.use_ai = self.ai_analyzer.available
        
        # Quick rules for obvious cases
        self.quick_rules = {
            'file not found': ('source_file_missing', 0.95, 'send_email'),
            'no such file': ('source_file_missing', 0.95, 'send_email'),
            'timeout': ('transient_error', 0.85, 'retry'),
            'connection refused': ('transient_error', 0.85, 'retry'),
        }
    
    def analyze(self, error_message: str, job_info: Dict) -> Dict:
        """
        Analyze using hybrid approach
        
        Args:
            error_message: Error message to analyze
            job_info: Job information
            
        Returns:
            Analysis result
        """
        error_lower = error_message.lower()
        
        # Try quick rules first (fast path)
        for pattern, (category, confidence, action) in self.quick_rules.items():
            if pattern in error_lower:
                result = {
                    'category': category,
                    'confidence': confidence,
                    'action': action,
                    'reasoning': f'Quick rule matched: {pattern}',
                    'method': 'rule_based'
                }
                logger.info(f"Quick rule matched: {pattern}")
                return result
        
        # Use AI for complex cases
        if self.use_ai:
            logger.info("Using AI for complex error analysis")
            result = self.ai_analyzer.analyze_error_with_ai(error_message, job_info)
            result['method'] = 'ai_powered'
            return result
        
        # Fallback to full rule-based analysis
        logger.info("Using full rule-based analysis")
        return self.ai_analyzer._fallback_analysis(error_message)
