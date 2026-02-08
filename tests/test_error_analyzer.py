"""
Unit tests for the Production Support Agent
"""

import unittest
from src.error_analyzer import ErrorAnalyzer, ErrorCategory
import yaml
import tempfile
import os


class TestErrorAnalyzer(unittest.TestCase):
    """Tests for the ErrorAnalyzer class"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test fixtures"""
        # Create a temporary config file for testing
        config_content = """
error_patterns:
  source_file_missing:
    - "file not found"
    - "no such file"
    - "source file not available"
  
  transient_errors:
    - "timeout"
    - "temporarily unavailable"
    - "connection refused"
  
  parameter_errors:
    - "invalid parameter"
    - "parameter mismatch"
    - "schema mismatch"
"""
        
        cls.temp_config = tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False
        )
        cls.temp_config.write(config_content)
        cls.temp_config.close()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test fixtures"""
        os.unlink(cls.temp_config.name)
    
    def setUp(self):
        """Set up for each test"""
        self.analyzer = ErrorAnalyzer(self.temp_config.name)
    
    def test_source_file_missing_detection(self):
        """Test detection of source file missing errors"""
        error_msg = "Error: Source file not found at /data/input.csv"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.SOURCE_FILE_MISSING)
        self.assertEqual(analysis['action'], 'send_email')
        self.assertGreater(analysis['confidence'], 0.9)
    
    def test_transient_error_detection(self):
        """Test detection of transient errors"""
        error_msg = "Connection timeout after 30 seconds"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.TRANSIENT_ERROR)
        self.assertEqual(analysis['action'], 'retry')
        self.assertGreater(analysis['confidence'], 0.8)
    
    def test_parameter_error_detection(self):
        """Test detection of parameter errors"""
        error_msg = "Invalid parameter: column 'id' not found, schema mismatch"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.PARAMETER_ERROR)
        self.assertEqual(analysis['action'], 'adjust_and_rerun')
        self.assertGreater(analysis['confidence'], 0.8)
    
    def test_unknown_error_detection(self):
        """Test detection of unknown errors"""
        error_msg = "Some weird error that doesn't match any pattern"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.UNKNOWN)
        self.assertEqual(analysis['action'], 'manual_review')
    
    def test_error_detail_extraction(self):
        """Test extraction of error details"""
        error_msg = "File /data/customer/sales.csv not found. Column 'customer_id' is missing"
        details = self.analyzer.extract_details(error_msg)
        
        self.assertTrue(details['has_file_path'])
        self.assertTrue(details['has_column_info'])
        self.assertIn('/data/customer/sales.csv', details['file_paths'])
        self.assertIn('customer_id', details['mentioned_columns'])
    
    def test_case_insensitive_matching(self):
        """Test case-insensitive error pattern matching"""
        error_msg = "FILE NOT FOUND at /path/to/file"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.SOURCE_FILE_MISSING)
    
    def test_partial_pattern_matching(self):
        """Test partial pattern matching in error messages"""
        error_msg = "Job failed with: no such file or directory"
        analysis = self.analyzer.analyze_error(error_msg)
        
        self.assertEqual(analysis['category'], ErrorCategory.SOURCE_FILE_MISSING)


class TestErrorAnalyzerEdgeCases(unittest.TestCase):
    """Test edge cases for ErrorAnalyzer"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test fixtures"""
        config_content = """
error_patterns:
  source_file_missing:
    - "file not found"
  transient_errors:
    - "timeout"
  parameter_errors:
    - "parameter"
"""
        
        cls.temp_config = tempfile.NamedTemporaryFile(
            mode='w', suffix='.yaml', delete=False
        )
        cls.temp_config.write(config_content)
        cls.temp_config.close()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test fixtures"""
        os.unlink(cls.temp_config.name)
    
    def setUp(self):
        """Set up for each test"""
        self.analyzer = ErrorAnalyzer(self.temp_config.name)
    
    def test_empty_error_message(self):
        """Test handling of empty error messages"""
        analysis = self.analyzer.analyze_error("")
        self.assertEqual(analysis['category'], ErrorCategory.UNKNOWN)
    
    def test_very_long_error_message(self):
        """Test handling of very long error messages"""
        long_error = "timeout " * 1000 + "at line 12345"
        analysis = self.analyzer.analyze_error(long_error)
        self.assertEqual(analysis['category'], ErrorCategory.TRANSIENT_ERROR)
    
    def test_special_characters_in_error(self):
        """Test handling of special characters"""
        error_msg = "Error: File@#$%^&*.csv not found!"
        analysis = self.analyzer.analyze_error(error_msg)
        # Should handle special characters gracefully
        self.assertIsNotNone(analysis)


if __name__ == '__main__':
    unittest.main()
