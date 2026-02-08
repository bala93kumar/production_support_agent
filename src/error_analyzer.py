"""
Error Analysis Module
Analyzes job errors and categorizes them for appropriate remediation.
"""

import re
from typing import Dict, List, Optional
from enum import Enum
import yaml


class ErrorCategory(str, Enum):
    """Categories of errors the agent can handle"""
    SOURCE_FILE_MISSING = "source_file_missing"
    TRANSIENT_ERROR = "transient_error"
    PARAMETER_ERROR = "parameter_error"
    UNKNOWN = "unknown"


class ErrorAnalyzer:
    """Analyzes error messages and categorizes them"""
    
    def __init__(self, config_path: str):
        """Initialize analyzer with config"""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
    
    def analyze_error(self, error_message: str) -> Dict:
        """
        Analyze an error message and return analysis results
        
        Args:
            error_message: The error message to analyze
            
        Returns:
            Dict with category, confidence, and recommended action
        """
        error_lower = error_message.lower()
        
        # Check for source file missing errors
        source_patterns = self.config['error_patterns']['source_file_missing']
        if self._matches_patterns(error_lower, source_patterns):
            return {
                'category': ErrorCategory.SOURCE_FILE_MISSING,
                'confidence': 0.95,
                'action': 'send_email',
                'reason': 'Source file not found or not available'
            }
        
        # Check for transient errors
        transient_patterns = self.config['error_patterns']['transient_errors']
        if self._matches_patterns(error_lower, transient_patterns):
            return {
                'category': ErrorCategory.TRANSIENT_ERROR,
                'confidence': 0.85,
                'action': 'retry',
                'reason': 'Transient error detected, retry should resolve'
            }
        
        # Check for parameter errors
        param_patterns = self.config['error_patterns']['parameter_errors']
        if self._matches_patterns(error_lower, param_patterns):
            return {
                'category': ErrorCategory.PARAMETER_ERROR,
                'confidence': 0.90,
                'action': 'adjust_and_rerun',
                'reason': 'Parameter or configuration issue detected'
            }
        
        # Unknown error
        return {
            'category': ErrorCategory.UNKNOWN,
            'confidence': 0.0,
            'action': 'manual_review',
            'reason': 'Error pattern not recognized, requires manual review'
        }
    
    def _matches_patterns(self, text: str, patterns: List[str]) -> bool:
        """Check if text matches any of the patterns"""
        for pattern in patterns:
            if re.search(re.escape(pattern.lower()), text):
                return True
        return False
    
    def extract_details(self, error_message: str) -> Dict:
        """
        Extract relevant details from error message
        
        Args:
            error_message: The error message
            
        Returns:
            Dict with extracted details
        """
        details = {
            'has_file_path': False,
            'has_column_info': False,
            'has_timestamp': False,
            'file_paths': [],
            'mentioned_columns': []
        }
        
        # Extract file paths
        file_paths = re.findall(r'/[\w/.]+|[A-Za-z]:\\[\w\\]+', error_message)
        if file_paths:
            details['has_file_path'] = True
            details['file_paths'] = file_paths
        
        # Extract column mentions
        column_matches = re.findall(r'column[s]?\s+[\'"]?(\w+)[\'"]?', error_message, re.IGNORECASE)
        if column_matches:
            details['has_column_info'] = True
            details['mentioned_columns'] = column_matches
        
        # Check for timestamp
        if re.search(r'\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}', error_message):
            details['has_timestamp'] = True
        
        return details
