"""
Custom exception classes for the growth operator system.
"""


class BaseError(Exception):
    """Base exception class for all growth operator errors"""
    
    def __init__(self, message: str, error_code: str = None, details: dict = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(BaseError):
    """Raised when data validation fails"""
    pass


class APIError(BaseError):
    """Raised when external API calls fail"""
    pass


class AuthenticationError(BaseError):
    """Raised when authentication fails"""
    pass


class CampaignError(BaseError):
    """Raised for campaign management errors"""
    pass


class ABTestError(BaseError):
    """Raised for A/B testing errors"""
    pass


class StatisticalError(BaseError):
    """Raised for statistical analysis errors"""
    pass


class KPIError(BaseError):
    """Raised for KPI tracking errors"""
    pass


class DataValidationError(BaseError):
    """Raised for data validation errors"""
    pass


class ContentError(BaseError):
    """Raised for content management errors"""
    pass


class SchedulingError(BaseError):
    """Raised for scheduling errors"""
    pass


class RevenueError(BaseError):
    """Raised for revenue optimization errors"""
    pass


class OptimizationError(BaseError):
    """Raised for optimization errors"""
    pass


class ConfigurationError(BaseError):
    """Raised for configuration errors"""
    pass


class TradingError(BaseError):
    """Raised for trading-related errors"""
    pass


class ForecastingError(BaseError):
    """Raised for forecasting errors"""
    pass


class AnalyticsError(BaseError):
    """Raised for analytics errors"""
    pass


class MonetizationError(BaseError):
    """Raised for API monetization errors"""
    pass


class SubscriptionError(BaseError):
    """Raised for subscription management errors"""
    pass


class AffiliateError(BaseError):
    """Raised for affiliate system errors"""
    pass


class CustomerAnalyticsError(BaseError):
    """Raised for customer analytics errors"""
    pass