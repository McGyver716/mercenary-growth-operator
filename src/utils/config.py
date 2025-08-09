"""
Configuration management system with environment-based settings and secrets handling.
"""

import os
import json
import yaml
from typing import Dict, Any, Optional, Union
from pathlib import Path
from dataclasses import dataclass, field

from .exceptions import ConfigurationError
from .logging import get_logger


@dataclass
class APIConfig:
    """API configuration settings"""
    tiktok_app_id: str = ""
    tiktok_app_secret: str = ""
    tiktok_access_token: str = ""
    youtube_api_key: str = ""
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    email_api_key: str = ""
    email_sender: str = ""
    openai_api_key: str = ""


@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    url: str = "sqlite:///growth_operator.db"
    pool_size: int = 10
    max_overflow: int = 20
    echo: bool = False


@dataclass
class RedisConfig:
    """Redis cache configuration"""
    host: str = "localhost"
    port: int = 6379
    password: str = ""
    db: int = 0


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    format: str = "json"
    file: str = "logs/growth_operator.log"
    max_file_size: int = 10485760  # 10MB
    backup_count: int = 5


@dataclass
class GrowthConfig:
    """Growth operator specific settings"""
    daily_revenue_target: float = 333.33  # $10k/month target
    monthly_customer_growth_rate: float = 0.15
    target_conversion_rate: float = 0.025
    max_ab_tests_concurrent: int = 5
    content_batch_size: int = 10
    automation_enabled: bool = True


@dataclass
class AppConfig:
    """Main application configuration"""
    environment: str = "development"
    debug: bool = False
    secret_key: str = ""
    api: APIConfig = field(default_factory=APIConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    growth: GrowthConfig = field(default_factory=GrowthConfig)


class ConfigManager:
    """
    Configuration management system with environment variable support,
    file-based configuration, and secret management.
    """
    
    def __init__(self, config_file: Optional[str] = None, env_prefix: str = "GROWTH_"):
        self.config_file = config_file
        self.env_prefix = env_prefix
        self.logger = get_logger(__name__)
        self._config: Optional[AppConfig] = None
    
    def load_config(self) -> AppConfig:
        """Load configuration from file and environment variables"""
        
        if self._config is not None:
            return self._config
        
        # Start with default configuration
        config_data = {}
        
        # Load from configuration file if provided
        if self.config_file:
            config_data = self._load_from_file(self.config_file)
        
        # Override with environment variables
        env_config = self._load_from_environment()
        config_data = self._merge_configs(config_data, env_config)
        
        # Create configuration object
        self._config = self._create_config_object(config_data)
        
        # Validate configuration
        self._validate_config(self._config)
        
        self.logger.info(f"Configuration loaded for environment: {self._config.environment}")
        return self._config
    
    def get_config(self) -> AppConfig:
        """Get current configuration (load if not already loaded)"""
        if self._config is None:
            return self.load_config()
        return self._config
    
    def reload_config(self) -> AppConfig:
        """Reload configuration from sources"""
        self._config = None
        return self.load_config()
    
    def _load_from_file(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from YAML or JSON file"""
        
        config_path = Path(config_file)
        
        if not config_path.exists():
            self.logger.warning(f"Configuration file not found: {config_file}")
            return {}
        
        try:
            with open(config_path, 'r') as f:
                if config_path.suffix.lower() in ['.yml', '.yaml']:
                    return yaml.safe_load(f) or {}
                elif config_path.suffix.lower() == '.json':
                    return json.load(f)
                else:
                    raise ConfigurationError(f"Unsupported config file format: {config_path.suffix}")
        
        except Exception as e:
            raise ConfigurationError(f"Failed to load config file {config_file}: {e}")
    
    def _load_from_environment(self) -> Dict[str, Any]:
        """Load configuration from environment variables"""
        
        env_config = {}
        
        # API configuration
        api_config = {}
        if os.getenv(f"{self.env_prefix}TIKTOK_APP_ID"):
            api_config['tiktok_app_id'] = os.getenv(f"{self.env_prefix}TIKTOK_APP_ID")
        if os.getenv(f"{self.env_prefix}TIKTOK_APP_SECRET"):
            api_config['tiktok_app_secret'] = os.getenv(f"{self.env_prefix}TIKTOK_APP_SECRET")
        if os.getenv(f"{self.env_prefix}YOUTUBE_API_KEY"):
            api_config['youtube_api_key'] = os.getenv(f"{self.env_prefix}YOUTUBE_API_KEY")
        if os.getenv(f"{self.env_prefix}EMAIL_API_KEY"):
            api_config['email_api_key'] = os.getenv(f"{self.env_prefix}EMAIL_API_KEY")
        if os.getenv(f"{self.env_prefix}OPENAI_API_KEY"):
            api_config['openai_api_key'] = os.getenv(f"{self.env_prefix}OPENAI_API_KEY")
        
        if api_config:
            env_config['api'] = api_config
        
        # Database configuration
        db_config = {}
        if os.getenv(f"{self.env_prefix}DATABASE_URL"):
            db_config['url'] = os.getenv(f"{self.env_prefix}DATABASE_URL")
        if os.getenv(f"{self.env_prefix}DB_POOL_SIZE"):
            db_config['pool_size'] = int(os.getenv(f"{self.env_prefix}DB_POOL_SIZE"))
        
        if db_config:
            env_config['database'] = db_config
        
        # Redis configuration
        redis_config = {}
        if os.getenv(f"{self.env_prefix}REDIS_HOST"):
            redis_config['host'] = os.getenv(f"{self.env_prefix}REDIS_HOST")
        if os.getenv(f"{self.env_prefix}REDIS_PORT"):
            redis_config['port'] = int(os.getenv(f"{self.env_prefix}REDIS_PORT"))
        if os.getenv(f"{self.env_prefix}REDIS_PASSWORD"):
            redis_config['password'] = os.getenv(f"{self.env_prefix}REDIS_PASSWORD")
        
        if redis_config:
            env_config['redis'] = redis_config
        
        # Application configuration
        if os.getenv(f"{self.env_prefix}ENVIRONMENT"):
            env_config['environment'] = os.getenv(f"{self.env_prefix}ENVIRONMENT")
        if os.getenv(f"{self.env_prefix}DEBUG"):
            env_config['debug'] = os.getenv(f"{self.env_prefix}DEBUG").lower() in ['true', '1', 'yes']
        if os.getenv(f"{self.env_prefix}SECRET_KEY"):
            env_config['secret_key'] = os.getenv(f"{self.env_prefix}SECRET_KEY")
        
        # Logging configuration
        logging_config = {}
        if os.getenv(f"{self.env_prefix}LOG_LEVEL"):
            logging_config['level'] = os.getenv(f"{self.env_prefix}LOG_LEVEL")
        if os.getenv(f"{self.env_prefix}LOG_FILE"):
            logging_config['file'] = os.getenv(f"{self.env_prefix}LOG_FILE")
        
        if logging_config:
            env_config['logging'] = logging_config
        
        # Growth configuration
        growth_config = {}
        if os.getenv(f"{self.env_prefix}DAILY_REVENUE_TARGET"):
            growth_config['daily_revenue_target'] = float(os.getenv(f"{self.env_prefix}DAILY_REVENUE_TARGET"))
        if os.getenv(f"{self.env_prefix}AUTOMATION_ENABLED"):
            growth_config['automation_enabled'] = os.getenv(f"{self.env_prefix}AUTOMATION_ENABLED").lower() in ['true', '1', 'yes']
        
        if growth_config:
            env_config['growth'] = growth_config
        
        return env_config
    
    def _merge_configs(self, base_config: Dict[str, Any], override_config: Dict[str, Any]) -> Dict[str, Any]:
        """Merge two configuration dictionaries"""
        
        merged = base_config.copy()
        
        for key, value in override_config.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def _create_config_object(self, config_data: Dict[str, Any]) -> AppConfig:
        """Create AppConfig object from configuration dictionary"""
        
        # Create nested configuration objects
        api_config = APIConfig(**config_data.get('api', {}))
        database_config = DatabaseConfig(**config_data.get('database', {}))
        redis_config = RedisConfig(**config_data.get('redis', {}))
        logging_config = LoggingConfig(**config_data.get('logging', {}))
        growth_config = GrowthConfig(**config_data.get('growth', {}))
        
        # Create main config object
        main_config_data = {k: v for k, v in config_data.items() 
                           if k not in ['api', 'database', 'redis', 'logging', 'growth']}
        
        app_config = AppConfig(
            api=api_config,
            database=database_config,
            redis=redis_config,
            logging=logging_config,
            growth=growth_config,
            **main_config_data
        )
        
        return app_config
    
    def _validate_config(self, config: AppConfig) -> None:
        """Validate configuration settings"""
        
        # Validate required settings for production
        if config.environment == "production":
            if not config.secret_key:
                raise ConfigurationError("SECRET_KEY is required for production environment")
            
            if not config.api.tiktok_app_id or not config.api.tiktok_app_secret:
                self.logger.warning("TikTok API credentials not configured")
            
            if not config.api.youtube_api_key:
                self.logger.warning("YouTube API credentials not configured")
            
            if not config.api.email_api_key:
                self.logger.warning("Email API credentials not configured")
        
        # Validate numeric ranges
        if config.growth.daily_revenue_target <= 0:
            raise ConfigurationError("Daily revenue target must be positive")
        
        if not 0 < config.growth.monthly_customer_growth_rate < 1:
            raise ConfigurationError("Monthly customer growth rate must be between 0 and 1")
        
        if not 0 < config.growth.target_conversion_rate < 1:
            raise ConfigurationError("Target conversion rate must be between 0 and 1")
        
        # Validate database URL format
        if config.database.url and not any(config.database.url.startswith(prefix) 
                                          for prefix in ['sqlite://', 'postgresql://', 'mysql://']):
            raise ConfigurationError("Database URL format not supported")
        
        self.logger.info("Configuration validation passed")
    
    def get_secret(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get secret value from environment or configuration"""
        
        # Try environment variable first (for secrets)
        env_value = os.getenv(f"{self.env_prefix}{key.upper()}")
        if env_value:
            return env_value
        
        # Try configuration file
        config = self.get_config()
        
        # Navigate nested configuration
        keys = key.lower().split('.')
        value = config
        
        for k in keys:
            if hasattr(value, k):
                value = getattr(value, k)
            else:
                return default
        
        return str(value) if value is not None else default