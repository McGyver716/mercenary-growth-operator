"""
API Monetization System - Usage tracking, billing, and revenue optimization for APIs.

This module implements a comprehensive API monetization platform with usage tracking,
rate limiting, tiered pricing, billing automation, and analytics for maximizing
API revenue streams.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
import json
from collections import defaultdict, deque

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, ValidationError


class PricingModel(Enum):
    FREE = "free"
    PAY_PER_USE = "pay_per_use"
    TIERED = "tiered"
    SUBSCRIPTION = "subscription"
    FREEMIUM = "freemium"
    HYBRID = "hybrid"


class RateLimitPeriod(Enum):
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    MONTH = "month"


class UsageMetricType(Enum):
    REQUESTS = "requests"
    DATA_TRANSFER = "data_transfer"
    COMPUTE_TIME = "compute_time"
    STORAGE = "storage"
    FEATURES = "features"


class ApiKeyStatus(Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    EXPIRED = "expired"


class BillingStatus(Enum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"
    REFUNDED = "refunded"


@dataclass
class ApiEndpoint:
    """API endpoint configuration"""
    id: str = field(default_factory=lambda: str(uuid4()))
    path: str = ""
    method: str = "GET"
    name: str = ""
    description: str = ""
    
    # Pricing configuration
    pricing_model: PricingModel = PricingModel.PAY_PER_USE
    base_cost_per_request: float = 0.01
    compute_cost_multiplier: float = 1.0
    
    # Rate limiting
    rate_limit: int = 1000  # requests per period
    rate_limit_period: RateLimitPeriod = RateLimitPeriod.HOUR
    
    # Features and access
    requires_authentication: bool = True
    premium_only: bool = False
    
    # Usage tracking
    total_requests: int = 0
    total_revenue: float = 0.0
    
    # Metadata
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ApiPlan:
    """API access plan with pricing tiers"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    
    # Pricing
    pricing_model: PricingModel = PricingModel.TIERED
    monthly_fee: float = 0.0
    included_requests: int = 0
    overage_rate: float = 0.001  # Cost per request over limit
    
    # Rate limits
    rate_limit_requests_per_minute: int = 60
    rate_limit_requests_per_hour: int = 1000
    rate_limit_requests_per_day: int = 10000
    
    # Features
    allowed_endpoints: List[str] = field(default_factory=list)
    premium_features: bool = False
    support_level: str = "basic"  # basic, priority, dedicated
    
    # Usage tracking
    active_subscribers: int = 0
    total_revenue: float = 0.0
    
    # Configuration
    is_public: bool = True
    is_active: bool = True
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ApiKey:
    """API key for accessing services"""
    id: str = field(default_factory=lambda: str(uuid4()))
    key: str = field(default_factory=lambda: f"ak_{str(uuid4()).replace('-', '')}")
    name: str = ""
    
    # Owner information
    customer_id: str = ""
    plan_id: str = ""
    
    # Status and limits
    status: ApiKeyStatus = ApiKeyStatus.ACTIVE
    current_usage: Dict[str, int] = field(default_factory=dict)
    usage_limits: Dict[str, int] = field(default_factory=dict)
    
    # Rate limiting state
    request_timestamps: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    # Usage tracking
    total_requests: int = 0
    total_data_transfer: int = 0
    total_compute_time: float = 0.0
    total_cost: float = 0.0
    
    # Billing
    current_month_usage: Dict[str, Any] = field(default_factory=dict)
    last_billing_date: Optional[datetime] = None
    
    # Security
    allowed_ips: List[str] = field(default_factory=list)
    allowed_domains: List[str] = field(default_factory=list)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    
    @property
    def is_expired(self) -> bool:
        """Check if API key is expired"""
        return self.expires_at and datetime.now() > self.expires_at


@dataclass
class ApiUsageRecord:
    """Individual API usage record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    api_key_id: str = ""
    customer_id: str = ""
    endpoint_id: str = ""
    
    # Request details
    method: str = "GET"
    path: str = ""
    status_code: int = 200
    response_time_ms: float = 0.0
    
    # Usage metrics
    requests_count: int = 1
    data_transfer_bytes: int = 0
    compute_time_seconds: float = 0.0
    
    # Billing
    cost: float = 0.0
    billing_tier: str = ""
    
    # Context
    ip_address: str = ""
    user_agent: str = ""
    request_id: str = ""
    
    # Timing
    timestamp: datetime = field(default_factory=datetime.now)
    billing_period: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m"))


@dataclass
class ApiBill:
    """Monthly API usage bill"""
    id: str = field(default_factory=lambda: str(uuid4()))
    customer_id: str = ""
    api_key_id: str = ""
    plan_id: str = ""
    
    # Billing period
    billing_period: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m"))
    period_start: datetime = field(default_factory=lambda: datetime.now().replace(day=1))
    period_end: datetime = field(default_factory=datetime.now)
    
    # Usage summary
    total_requests: int = 0
    total_data_transfer: int = 0
    total_compute_time: float = 0.0
    
    # Billing amounts
    subscription_fee: float = 0.0
    usage_charges: float = 0.0
    overage_charges: float = 0.0
    total_amount: float = 0.0
    
    # Status
    status: BillingStatus = BillingStatus.PENDING
    
    # Details
    usage_breakdown: Dict[str, Any] = field(default_factory=dict)
    line_items: List[Dict[str, Any]] = field(default_factory=list)
    
    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    due_date: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))


class RateLimiter:
    """Rate limiting for API requests"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.RateLimiter")
    
    def is_rate_limited(self, 
                       api_key: ApiKey, 
                       endpoint: ApiEndpoint,
                       current_time: Optional[datetime] = None) -> Tuple[bool, Dict[str, Any]]:
        """Check if request should be rate limited"""
        
        if not current_time:
            current_time = datetime.now()
        
        current_timestamp = current_time.timestamp()
        
        # Clean old timestamps based on rate limit period
        if endpoint.rate_limit_period == RateLimitPeriod.MINUTE:
            cutoff = current_timestamp - 60
        elif endpoint.rate_limit_period == RateLimitPeriod.HOUR:
            cutoff = current_timestamp - 3600
        elif endpoint.rate_limit_period == RateLimitPeriod.DAY:
            cutoff = current_timestamp - 86400
        else:  # MONTH
            cutoff = current_timestamp - (30 * 86400)
        
        # Remove old timestamps
        while api_key.request_timestamps and api_key.request_timestamps[0] < cutoff:
            api_key.request_timestamps.popleft()
        
        # Check if limit is exceeded
        current_requests = len(api_key.request_timestamps)
        is_limited = current_requests >= endpoint.rate_limit
        
        rate_limit_info = {
            'limit': endpoint.rate_limit,
            'period': endpoint.rate_limit_period.value,
            'current_usage': current_requests,
            'remaining': max(0, endpoint.rate_limit - current_requests),
            'reset_time': cutoff + (60 if endpoint.rate_limit_period == RateLimitPeriod.MINUTE else
                                  3600 if endpoint.rate_limit_period == RateLimitPeriod.HOUR else
                                  86400 if endpoint.rate_limit_period == RateLimitPeriod.DAY else
                                  30 * 86400)
        }
        
        if not is_limited:
            # Add current timestamp
            api_key.request_timestamps.append(current_timestamp)
        
        return is_limited, rate_limit_info


class UsageCalculator:
    """Calculate costs and usage metrics"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.UsageCalculator")
    
    def calculate_request_cost(self,
                             endpoint: ApiEndpoint,
                             plan: ApiPlan,
                             usage_metrics: Dict[str, Any]) -> float:
        """Calculate cost for a single request"""
        
        base_cost = 0.0
        
        if plan.pricing_model == PricingModel.FREE:
            return 0.0
        
        elif plan.pricing_model == PricingModel.PAY_PER_USE:
            base_cost = endpoint.base_cost_per_request
            
            # Add compute time multiplier
            compute_time = usage_metrics.get('compute_time_seconds', 0)
            base_cost += compute_time * endpoint.compute_cost_multiplier
            
        elif plan.pricing_model == PricingModel.TIERED:
            # Check if within included requests
            current_usage = usage_metrics.get('monthly_requests', 0)
            if current_usage > plan.included_requests:
                base_cost = plan.overage_rate
        
        elif plan.pricing_model == PricingModel.FREEMIUM:
            # Free up to limit, then pay per use
            current_usage = usage_metrics.get('monthly_requests', 0)
            if current_usage > plan.included_requests:
                base_cost = endpoint.base_cost_per_request
        
        # Apply any multipliers based on data transfer
        data_transfer_gb = usage_metrics.get('data_transfer_bytes', 0) / (1024 ** 3)
        if data_transfer_gb > 1:  # Over 1GB
            base_cost *= (1 + data_transfer_gb * 0.1)  # 10% increase per GB
        
        return round(base_cost, 6)  # Round to 6 decimal places


class ApiMonetization:
    """
    Comprehensive API Monetization System
    
    Manages API access, usage tracking, billing, rate limiting,
    and revenue optimization for API-based services.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Components
        self.rate_limiter = RateLimiter()
        self.usage_calculator = UsageCalculator()
        
        # Data storage
        self.endpoints: Dict[str, ApiEndpoint] = {}
        self.plans: Dict[str, ApiPlan] = {}
        self.api_keys: Dict[str, ApiKey] = {}
        self.usage_records: List[ApiUsageRecord] = []
        self.bills: List[ApiBill] = []
        
        # In-memory usage tracking
        self.daily_usage_cache: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        
        # Initialize default configuration
        self._initialize_default_endpoints()
        self._initialize_default_plans()
        
        self.logger.info("API Monetization System initialized")
    
    def create_endpoint(self,
                       path: str,
                       method: str = "GET",
                       name: str = "",
                       pricing_model: PricingModel = PricingModel.PAY_PER_USE,
                       base_cost_per_request: float = 0.001,
                       rate_limit: int = 1000,
                       rate_limit_period: RateLimitPeriod = RateLimitPeriod.HOUR) -> str:
        """Create a new API endpoint"""
        
        endpoint = ApiEndpoint(
            path=path,
            method=method,
            name=name or f"{method} {path}",
            pricing_model=pricing_model,
            base_cost_per_request=base_cost_per_request,
            rate_limit=rate_limit,
            rate_limit_period=rate_limit_period
        )
        
        self.endpoints[endpoint.id] = endpoint
        
        self.logger.info(f"Created API endpoint: {method} {path}")
        return endpoint.id
    
    def create_plan(self,
                   name: str,
                   pricing_model: PricingModel = PricingModel.TIERED,
                   monthly_fee: float = 0.0,
                   included_requests: int = 1000,
                   overage_rate: float = 0.001,
                   rate_limit_per_minute: int = 60) -> str:
        """Create a new API access plan"""
        
        plan = ApiPlan(
            name=name,
            pricing_model=pricing_model,
            monthly_fee=monthly_fee,
            included_requests=included_requests,
            overage_rate=overage_rate,
            rate_limit_requests_per_minute=rate_limit_per_minute,
            rate_limit_requests_per_hour=rate_limit_per_minute * 60,
            rate_limit_requests_per_day=rate_limit_per_minute * 60 * 24
        )
        
        self.plans[plan.id] = plan
        
        self.logger.info(f"Created API plan: {name} (${monthly_fee:.2f}/month)")
        return plan.id
    
    def create_api_key(self,
                      customer_id: str,
                      plan_id: str,
                      name: str = "",
                      expires_in_days: Optional[int] = None) -> str:
        """Create a new API key for a customer"""
        
        plan = self.plans.get(plan_id)
        if not plan:
            raise ValidationError(f"Plan {plan_id} not found")
        
        if not plan.is_active:
            raise ValidationError(f"Plan {plan_id} is not active")
        
        # Set expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now() + timedelta(days=expires_in_days)
        
        api_key = ApiKey(
            name=name or f"API Key - {plan.name}",
            customer_id=customer_id,
            plan_id=plan_id,
            expires_at=expires_at,
            usage_limits={
                'requests_per_minute': plan.rate_limit_requests_per_minute,
                'requests_per_hour': plan.rate_limit_requests_per_hour,
                'requests_per_day': plan.rate_limit_requests_per_day
            }
        )
        
        self.api_keys[api_key.key] = api_key
        plan.active_subscribers += 1
        
        self.logger.info(f"Created API key for customer {customer_id}: {api_key.key[:12]}...")
        return api_key.key
    
    def track_api_usage(self,
                       api_key: str,
                       endpoint_path: str,
                       method: str = "GET",
                       status_code: int = 200,
                       response_time_ms: float = 0.0,
                       data_transfer_bytes: int = 0,
                       compute_time_seconds: float = 0.0,
                       ip_address: str = "",
                       user_agent: str = "") -> Dict[str, Any]:
        """Track API usage and calculate billing"""
        
        # Get API key
        api_key_obj = self.api_keys.get(api_key)
        if not api_key_obj:
            return {'error': 'Invalid API key', 'status': 'unauthorized'}
        
        if api_key_obj.status != ApiKeyStatus.ACTIVE:
            return {'error': f'API key status: {api_key_obj.status.value}', 'status': 'forbidden'}
        
        if api_key_obj.is_expired:
            api_key_obj.status = ApiKeyStatus.EXPIRED
            return {'error': 'API key expired', 'status': 'forbidden'}
        
        # Find endpoint
        endpoint = next((e for e in self.endpoints.values() 
                        if e.path == endpoint_path and e.method == method), None)
        if not endpoint:
            # Create endpoint on-the-fly for unknown endpoints
            endpoint_id = self.create_endpoint(endpoint_path, method, f"{method} {endpoint_path}")
            endpoint = self.endpoints[endpoint_id]
        
        # Get plan
        plan = self.plans.get(api_key_obj.plan_id)
        if not plan:
            return {'error': 'Invalid plan', 'status': 'forbidden'}
        
        # Check rate limits
        is_limited, rate_limit_info = self.rate_limiter.is_rate_limited(api_key_obj, endpoint)
        if is_limited:
            return {
                'error': 'Rate limit exceeded',
                'status': 'rate_limited',
                'rate_limit_info': rate_limit_info
            }
        
        # Calculate usage metrics for cost calculation
        current_month = datetime.now().strftime("%Y-%m")
        monthly_usage = api_key_obj.current_month_usage.get(current_month, {})
        
        usage_metrics = {
            'monthly_requests': monthly_usage.get('requests', 0),
            'compute_time_seconds': compute_time_seconds,
            'data_transfer_bytes': data_transfer_bytes
        }
        
        # Calculate cost
        cost = self.usage_calculator.calculate_request_cost(endpoint, plan, usage_metrics)
        
        # Create usage record
        usage_record = ApiUsageRecord(
            api_key_id=api_key,
            customer_id=api_key_obj.customer_id,
            endpoint_id=endpoint.id,
            method=method,
            path=endpoint_path,
            status_code=status_code,
            response_time_ms=response_time_ms,
            data_transfer_bytes=data_transfer_bytes,
            compute_time_seconds=compute_time_seconds,
            cost=cost,
            billing_tier=plan.name,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Update usage tracking
        self.usage_records.append(usage_record)
        
        # Update API key metrics
        api_key_obj.total_requests += 1
        api_key_obj.total_data_transfer += data_transfer_bytes
        api_key_obj.total_compute_time += compute_time_seconds
        api_key_obj.total_cost += cost
        api_key_obj.last_used_at = datetime.now()
        
        # Update monthly usage
        if current_month not in api_key_obj.current_month_usage:
            api_key_obj.current_month_usage[current_month] = {
                'requests': 0,
                'data_transfer': 0,
                'compute_time': 0.0,
                'cost': 0.0
            }
        
        api_key_obj.current_month_usage[current_month]['requests'] += 1
        api_key_obj.current_month_usage[current_month]['data_transfer'] += data_transfer_bytes
        api_key_obj.current_month_usage[current_month]['compute_time'] += compute_time_seconds
        api_key_obj.current_month_usage[current_month]['cost'] += cost
        
        # Update endpoint metrics
        endpoint.total_requests += 1
        endpoint.total_revenue += cost
        
        # Update plan metrics  
        plan.total_revenue += cost
        
        # Update daily cache
        today = datetime.now().strftime("%Y-%m-%d")
        self.daily_usage_cache[api_key][today] += 1
        
        usage_response = {
            'status': 'success',
            'usage': {
                'requests_this_month': api_key_obj.current_month_usage[current_month]['requests'],
                'cost_this_month': api_key_obj.current_month_usage[current_month]['cost'],
                'request_cost': cost,
                'remaining_included': max(0, plan.included_requests - api_key_obj.current_month_usage[current_month]['requests'])
            },
            'rate_limit_info': rate_limit_info
        }
        
        return usage_response
    
    def generate_monthly_bill(self, 
                            api_key: str,
                            billing_month: Optional[str] = None) -> str:
        """Generate monthly bill for an API key"""
        
        api_key_obj = self.api_keys.get(api_key)
        if not api_key_obj:
            raise ValidationError(f"API key {api_key} not found")
        
        plan = self.plans.get(api_key_obj.plan_id)
        if not plan:
            raise ValidationError(f"Plan {api_key_obj.plan_id} not found")
        
        if not billing_month:
            billing_month = datetime.now().strftime("%Y-%m")
        
        # Check if bill already exists
        existing_bill = next((b for b in self.bills 
                            if b.api_key_id == api_key and b.billing_period == billing_month), None)
        if existing_bill:
            return existing_bill.id
        
        # Get usage records for the month
        month_usage_records = [
            record for record in self.usage_records
            if record.api_key_id == api_key and record.billing_period == billing_month
        ]
        
        # Calculate usage metrics
        total_requests = len(month_usage_records)
        total_data_transfer = sum(record.data_transfer_bytes for record in month_usage_records)
        total_compute_time = sum(record.compute_time_seconds for record in month_usage_records)
        total_usage_cost = sum(record.cost for record in month_usage_records)
        
        # Calculate charges
        subscription_fee = plan.monthly_fee
        usage_charges = total_usage_cost
        
        # Calculate overages for tiered plans
        overage_charges = 0.0
        if plan.pricing_model == PricingModel.TIERED and total_requests > plan.included_requests:
            overage_requests = total_requests - plan.included_requests
            overage_charges = overage_requests * plan.overage_rate
        
        total_amount = subscription_fee + usage_charges + overage_charges
        
        # Create bill
        bill = ApiBill(
            customer_id=api_key_obj.customer_id,
            api_key_id=api_key,
            plan_id=plan.id,
            billing_period=billing_month,
            total_requests=total_requests,
            total_data_transfer=total_data_transfer,
            total_compute_time=total_compute_time,
            subscription_fee=subscription_fee,
            usage_charges=usage_charges,
            overage_charges=overage_charges,
            total_amount=total_amount,
            usage_breakdown={
                'plan_name': plan.name,
                'included_requests': plan.included_requests,
                'actual_requests': total_requests,
                'overage_requests': max(0, total_requests - plan.included_requests),
                'data_transfer_gb': total_data_transfer / (1024**3),
                'compute_hours': total_compute_time / 3600
            }
        )
        
        # Add line items
        if subscription_fee > 0:
            bill.line_items.append({
                'description': f"{plan.name} Monthly Subscription",
                'quantity': 1,
                'rate': subscription_fee,
                'amount': subscription_fee
            })
        
        if plan.included_requests > 0:
            bill.line_items.append({
                'description': f"Included API Requests",
                'quantity': min(total_requests, plan.included_requests),
                'rate': 0.0,
                'amount': 0.0
            })
        
        if overage_charges > 0:
            overage_requests = total_requests - plan.included_requests
            bill.line_items.append({
                'description': f"Overage API Requests",
                'quantity': overage_requests,
                'rate': plan.overage_rate,
                'amount': overage_charges
            })
        
        if usage_charges > 0 and plan.pricing_model == PricingModel.PAY_PER_USE:
            bill.line_items.append({
                'description': "API Usage Charges",
                'quantity': total_requests,
                'rate': usage_charges / total_requests if total_requests > 0 else 0,
                'amount': usage_charges
            })
        
        self.bills.append(bill)
        
        self.logger.info(f"Generated bill for API key {api_key[:12]}...: ${total_amount:.2f}")
        return bill.id
    
    def get_usage_analytics(self, 
                          start_date: Optional[datetime] = None,
                          end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get comprehensive API usage analytics"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        # Filter usage records
        period_records = [
            record for record in self.usage_records
            if start_date <= record.timestamp <= end_date
        ]
        
        # Calculate overall metrics
        total_requests = len(period_records)
        total_revenue = sum(record.cost for record in period_records)
        total_data_transfer = sum(record.data_transfer_bytes for record in period_records)
        
        # Active API keys
        active_keys = len([key for key in self.api_keys.values() if key.status == ApiKeyStatus.ACTIVE])
        
        # Top endpoints by usage
        endpoint_usage = defaultdict(lambda: {'requests': 0, 'revenue': 0.0})
        for record in period_records:
            endpoint_key = f"{record.method} {record.path}"
            endpoint_usage[endpoint_key]['requests'] += 1
            endpoint_usage[endpoint_key]['revenue'] += record.cost
        
        top_endpoints = sorted(
            [{'endpoint': k, **v} for k, v in endpoint_usage.items()],
            key=lambda x: x['requests'],
            reverse=True
        )[:10]
        
        # Revenue by plan
        plan_revenue = defaultdict(lambda: {'revenue': 0.0, 'requests': 0, 'customers': set()})
        for record in period_records:
            api_key_obj = self.api_keys.get(record.api_key_id)
            if api_key_obj:
                plan = self.plans.get(api_key_obj.plan_id)
                if plan:
                    plan_revenue[plan.name]['revenue'] += record.cost
                    plan_revenue[plan.name]['requests'] += 1
                    plan_revenue[plan.name]['customers'].add(record.customer_id)
        
        # Convert sets to counts
        plan_stats = []
        for plan_name, stats in plan_revenue.items():
            plan_stats.append({
                'plan_name': plan_name,
                'revenue': stats['revenue'],
                'requests': stats['requests'],
                'unique_customers': len(stats['customers'])
            })
        
        plan_stats.sort(key=lambda x: x['revenue'], reverse=True)
        
        # Usage patterns (hourly distribution)
        hourly_usage = defaultdict(int)
        for record in period_records:
            hour = record.timestamp.hour
            hourly_usage[hour] += 1
        
        analytics = {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'days': (end_date - start_date).days
            },
            'overview': {
                'total_requests': total_requests,
                'total_revenue': total_revenue,
                'average_revenue_per_request': total_revenue / total_requests if total_requests > 0 else 0,
                'total_data_transfer_gb': total_data_transfer / (1024**3),
                'active_api_keys': active_keys,
                'total_customers': len(set(record.customer_id for record in period_records))
            },
            'top_endpoints': top_endpoints,
            'plan_performance': plan_stats,
            'usage_patterns': {
                'hourly_distribution': dict(hourly_usage),
                'peak_hour': max(hourly_usage, key=hourly_usage.get) if hourly_usage else 0,
                'requests_per_day': total_requests / max(1, (end_date - start_date).days)
            },
            'billing_metrics': {
                'total_bills_generated': len([b for b in self.bills if start_date <= b.generated_at <= end_date]),
                'total_billing_amount': sum(b.total_amount for b in self.bills if start_date <= b.generated_at <= end_date),
                'average_bill_amount': statistics.mean([b.total_amount for b in self.bills if start_date <= b.generated_at <= end_date and b.total_amount > 0]) if self.bills else 0
            }
        }
        
        return analytics
    
    def optimize_pricing(self) -> Dict[str, Any]:
        """Optimize API pricing based on usage patterns"""
        
        optimization_results = {
            'timestamp': datetime.now().isoformat(),
            'endpoint_optimizations': [],
            'plan_optimizations': [],
            'recommendations': []
        }
        
        # Analyze endpoint performance
        for endpoint_id, endpoint in self.endpoints.items():
            if endpoint.total_requests > 100:  # Only optimize endpoints with significant usage
                
                # Calculate metrics
                average_revenue_per_request = endpoint.total_revenue / endpoint.total_requests
                recent_usage = len([r for r in self.usage_records 
                                  if r.endpoint_id == endpoint_id 
                                  and (datetime.now() - r.timestamp).days <= 7])
                
                recommendation = {}
                
                # High usage, low revenue endpoints
                if recent_usage > 50 and average_revenue_per_request < 0.001:
                    recommendation = {
                        'action': 'increase_pricing',
                        'current_cost': endpoint.base_cost_per_request,
                        'suggested_cost': endpoint.base_cost_per_request * 1.5,
                        'reason': 'High usage but low revenue per request'
                    }
                
                # Low usage endpoints
                elif recent_usage < 10:
                    recommendation = {
                        'action': 'review_necessity',
                        'reason': 'Low usage - consider deprecating or marketing better'
                    }
                
                if recommendation:
                    optimization_results['endpoint_optimizations'].append({
                        'endpoint': f"{endpoint.method} {endpoint.path}",
                        'current_metrics': {
                            'total_requests': endpoint.total_requests,
                            'total_revenue': endpoint.total_revenue,
                            'avg_revenue_per_request': average_revenue_per_request,
                            'recent_weekly_usage': recent_usage
                        },
                        'recommendation': recommendation
                    })
        
        # Analyze plan performance
        for plan_id, plan in self.plans.items():
            if plan.active_subscribers > 5:  # Only analyze plans with multiple subscribers
                
                # Calculate average revenue per subscriber
                monthly_revenue_per_subscriber = plan.total_revenue / plan.active_subscribers / 12  # Rough annual estimate
                
                plan_optimization = {
                    'plan_name': plan.name,
                    'current_metrics': {
                        'active_subscribers': plan.active_subscribers,
                        'monthly_fee': plan.monthly_fee,
                        'included_requests': plan.included_requests,
                        'overage_rate': plan.overage_rate,
                        'revenue_per_subscriber': monthly_revenue_per_subscriber
                    }
                }
                
                # Low revenue per subscriber
                if monthly_revenue_per_subscriber < plan.monthly_fee * 0.8:
                    plan_optimization['recommendation'] = {
                        'action': 'reduce_included_requests',
                        'reason': 'Subscribers not generating enough overage revenue',
                        'suggested_included_requests': int(plan.included_requests * 0.8)
                    }
                
                # High overage usage
                elif monthly_revenue_per_subscriber > plan.monthly_fee * 2:
                    plan_optimization['recommendation'] = {
                        'action': 'create_higher_tier',
                        'reason': 'High overage usage indicates demand for higher tier',
                        'suggested_tier_price': plan.monthly_fee * 2,
                        'suggested_included_requests': plan.included_requests * 3
                    }
                
                if 'recommendation' in plan_optimization:
                    optimization_results['plan_optimizations'].append(plan_optimization)
        
        # General recommendations
        total_revenue = sum(plan.total_revenue for plan in self.plans.values())
        total_requests = sum(len([r for r in self.usage_records if r.api_key_id in self.api_keys]) for _ in [None])
        
        if total_revenue > 0:
            avg_revenue_per_request = total_revenue / max(1, total_requests)
            
            if avg_revenue_per_request < 0.001:
                optimization_results['recommendations'].append(
                    "Overall revenue per request is low. Consider implementing minimum charges or premium tiers."
                )
            
            if len(self.plans) < 3:
                optimization_results['recommendations'].append(
                    "Consider adding more pricing tiers to capture different customer segments."
                )
        
        return optimization_results
    
    def _initialize_default_endpoints(self):
        """Initialize default API endpoints"""
        
        default_endpoints = [
            {'path': '/api/content/generate', 'method': 'POST', 'cost': 0.01, 'name': 'Content Generation'},
            {'path': '/api/analytics/report', 'method': 'GET', 'cost': 0.005, 'name': 'Analytics Report'},
            {'path': '/api/seo/analyze', 'method': 'POST', 'cost': 0.02, 'name': 'SEO Analysis'},
            {'path': '/api/social/schedule', 'method': 'POST', 'cost': 0.003, 'name': 'Social Media Scheduling'},
            {'path': '/api/keywords/research', 'method': 'GET', 'cost': 0.01, 'name': 'Keyword Research'}
        ]
        
        for endpoint_config in default_endpoints:
            endpoint = ApiEndpoint(
                path=endpoint_config['path'],
                method=endpoint_config['method'],
                name=endpoint_config['name'],
                base_cost_per_request=endpoint_config['cost']
            )
            self.endpoints[endpoint.id] = endpoint
    
    def _initialize_default_plans(self):
        """Initialize default API plans"""
        
        default_plans = [
            {
                'name': 'Free',
                'pricing_model': PricingModel.FREEMIUM,
                'monthly_fee': 0.0,
                'included_requests': 1000,
                'overage_rate': 0.002,
                'rate_limit_per_minute': 10
            },
            {
                'name': 'Starter',
                'pricing_model': PricingModel.TIERED,
                'monthly_fee': 19.99,
                'included_requests': 10000,
                'overage_rate': 0.001,
                'rate_limit_per_minute': 60
            },
            {
                'name': 'Professional',
                'pricing_model': PricingModel.TIERED,
                'monthly_fee': 99.99,
                'included_requests': 100000,
                'overage_rate': 0.0008,
                'rate_limit_per_minute': 300
            },
            {
                'name': 'Enterprise',
                'pricing_model': PricingModel.HYBRID,
                'monthly_fee': 499.99,
                'included_requests': 1000000,
                'overage_rate': 0.0005,
                'rate_limit_per_minute': 1000
            }
        ]
        
        for plan_config in default_plans:
            plan = ApiPlan(
                name=plan_config['name'],
                pricing_model=plan_config['pricing_model'],
                monthly_fee=plan_config['monthly_fee'],
                included_requests=plan_config['included_requests'],
                overage_rate=plan_config['overage_rate'],
                rate_limit_requests_per_minute=plan_config['rate_limit_per_minute'],
                rate_limit_requests_per_hour=plan_config['rate_limit_per_minute'] * 60,
                rate_limit_requests_per_day=plan_config['rate_limit_per_minute'] * 60 * 24
            )
            self.plans[plan.id] = plan