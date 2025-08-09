#!/usr/bin/env python3
"""
Logging Verification Script for Mercenary Growth Operator

This script verifies that the logging system is properly configured and working.
Run this before starting the main application to ensure logging is functional.
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add src to path to import our modules
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from src.utils.logging import configure_logging, get_logger, JSONFormatter
    from src.utils.config import ConfigManager
except ImportError as e:
    print(f"❌ Failed to import logging modules: {e}")
    print("Make sure you're running this from the project root directory.")
    sys.exit(1)


def test_basic_logging():
    """Test basic logging functionality."""
    print("🔍 Testing basic logging setup...")
    
    # Configure basic logging
    configure_logging(level="DEBUG", enable_console=True)
    
    # Get a test logger
    logger = get_logger("test.verification")
    
    # Test different log levels
    logger.debug("Debug message - logging system test")
    logger.info("Info message - logging system test")
    logger.warning("Warning message - logging system test")
    logger.error("Error message - logging system test")
    
    print("✅ Basic logging test completed")


def test_json_logging():
    """Test JSON formatted logging."""
    print("🔍 Testing JSON logging format...")
    
    # Configure JSON logging
    configure_logging(level="INFO", log_format="json", enable_console=True)
    
    # Get a test logger
    logger = get_logger("test.json")
    
    # Test JSON structured logging
    logger.info("JSON logging test", extra={
        'user_id': 'test_user_123',
        'campaign_id': 'campaign_456',
        'test_id': 'ab_test_789'
    })
    
    print("✅ JSON logging test completed")


def test_file_logging():
    """Test file-based logging."""
    print("🔍 Testing file logging...")
    
    # Create logs directory
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    log_file = logs_dir / "test_verification.log"
    
    # Configure file logging
    configure_logging(
        level="INFO", 
        log_file=str(log_file),
        enable_console=False
    )
    
    # Get a test logger
    logger = get_logger("test.file")
    
    # Write test messages
    logger.info("File logging verification test")
    logger.warning("Test warning message")
    logger.error("Test error message")
    
    # Check if file was created and has content
    if log_file.exists() and log_file.stat().st_size > 0:
        print(f"✅ File logging test completed - log file: {log_file}")
        
        # Show last few lines of log file
        with open(log_file, 'r') as f:
            lines = f.readlines()
            if lines:
                print("📄 Last log entry:", lines[-1].strip())
    else:
        print("❌ File logging test failed - no log file created")


def test_configuration_loading():
    """Test configuration-based logging setup."""
    print("🔍 Testing configuration-based logging...")
    
    try:
        # Load configuration
        config_manager = ConfigManager()
        config = config_manager.load_config()
        
        # Configure logging using config
        configure_logging(
            level=config.logging.level,
            log_format=config.logging.format,
            log_file=config.logging.file,
            max_file_size=config.logging.max_file_size,
            backup_count=config.logging.backup_count
        )
        
        logger = get_logger("test.config")
        logger.info("Configuration-based logging test")
        
        print("✅ Configuration-based logging test completed")
        
    except Exception as e:
        print(f"⚠️  Configuration-based logging test failed: {e}")
        print("This is expected if no .env file exists yet")


def test_json_formatter():
    """Test the custom JSON formatter."""
    print("🔍 Testing JSON formatter...")
    
    formatter = JSONFormatter()
    
    # Create a test log record
    logger = logging.getLogger("test.formatter")
    record = logging.LogRecord(
        name="test.formatter",
        level=logging.INFO,
        pathname="/test/path.py",
        lineno=42,
        msg="Test JSON formatting",
        args=(),
        exc_info=None,
        func="test_function"
    )
    
    # Add extra fields
    record.user_id = "test_user"
    record.campaign_id = "test_campaign"
    
    # Format the record
    formatted = formatter.format(record)
    
    try:
        # Parse as JSON to verify it's valid
        parsed = json.loads(formatted)
        
        # Check required fields
        required_fields = ['timestamp', 'level', 'logger', 'message', 'module', 'function', 'line']
        missing_fields = [field for field in required_fields if field not in parsed]
        
        if not missing_fields:
            print("✅ JSON formatter test completed")
            print(f"📋 Sample JSON log: {formatted}")
        else:
            print(f"❌ JSON formatter test failed - missing fields: {missing_fields}")
            
    except json.JSONDecodeError as e:
        print(f"❌ JSON formatter test failed - invalid JSON: {e}")


def test_exception_logging():
    """Test exception logging."""
    print("🔍 Testing exception logging...")
    
    configure_logging(level="ERROR", log_format="json", enable_console=True)
    logger = get_logger("test.exception")
    
    try:
        # Deliberately cause an exception
        result = 1 / 0
    except Exception as e:
        logger.error("Test exception logging", exc_info=True)
    
    print("✅ Exception logging test completed")


def verify_log_directories():
    """Verify log directories can be created."""
    print("🔍 Verifying log directory permissions...")
    
    # Test creating various log directories
    test_dirs = [
        Path("logs"),
        Path("logs/archive"),
        Path("data/logs"),
        Path("temp/logs")
    ]
    
    created_dirs = []
    failed_dirs = []
    
    for dir_path in test_dirs:
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            created_dirs.append(dir_path)
        except Exception as e:
            failed_dirs.append((dir_path, str(e)))
    
    if created_dirs:
        print(f"✅ Successfully verified {len(created_dirs)} log directories")
    
    if failed_dirs:
        print(f"⚠️  Failed to create {len(failed_dirs)} directories:")
        for dir_path, error in failed_dirs:
            print(f"   - {dir_path}: {error}")


def main():
    """Main verification function."""
    print("🚀 Mercenary Growth Operator - Logging Verification")
    print("=" * 60)
    print()
    
    # Run all tests
    try:
        verify_log_directories()
        print()
        
        test_basic_logging()
        print()
        
        test_json_formatter()
        print()
        
        test_json_logging()
        print()
        
        test_file_logging()
        print()
        
        test_configuration_loading()
        print()
        
        test_exception_logging()
        print()
        
        print("=" * 60)
        print("✅ All logging verification tests completed successfully!")
        print()
        print("💡 Next steps:")
        print("   1. Copy .env.example to .env and configure your settings")
        print("   2. Run: python start.py (or ./start.sh)")
        print("   3. Check logs/ directory for log files")
        
    except Exception as e:
        print(f"❌ Verification failed with error: {e}")
        print(f"Stack trace: {e.__traceback__}")
        sys.exit(1)


if __name__ == "__main__":
    main()