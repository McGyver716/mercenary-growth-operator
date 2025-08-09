"""
Customer Analytics - Advanced customer lifetime value and predictive analytics.

This module implements sophisticated customer analytics including CLV calculation,
churn prediction, customer segmentation, and behavioral analysis using machine
learning techniques for revenue optimization.
"""

import asyncio
import logging
import math
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
import json
from collections import defaultdict

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, OptimizationError


class CustomerTier(Enum):
    BRONZE = "bronze"
    SILVER = "silver" 
    GOLD = "gold"
    PLATINUM = "platinum"
    DIAMOND = "diamond"


class CustomerSegment(Enum):
    NEW_CUSTOMER = "new_customer"
    ACTIVE_CUSTOMER = "active_customer"
    AT_RISK = "at_risk"
    CHURNED = "churned"
    VIP = "vip"
    PRICE_SENSITIVE = "price_sensitive"
    LOYAL = "loyal"
    OCCASIONAL = "occasional"


class PurchaseBehavior(Enum):
    IMPULSE_BUYER = "impulse_buyer"
    RESEARCHER = "researcher"
    BARGAIN_HUNTER = "bargain_hunter"
    PREMIUM_BUYER = "premium_buyer"
    BULK_BUYER = "bulk_buyer"
    SEASONAL = "seasonal"


@dataclass
class Purchase:
    """Individual purchase record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    customer_id: str = ""
    amount: float = 0.0
    currency: str = "USD"
    product_id: Optional[str] = None
    category: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Purchase context
    channel: str = "direct"  # direct, affiliate, social, email, etc.
    campaign_id: Optional[str] = None
    discount_applied: float = 0.0
    
    # Product details
    quantity: int = 1
    unit_price: float = 0.0
    
    def __post_init__(self):
        if self.unit_price == 0.0 and self.quantity > 0:
            self.unit_price = self.amount / self.quantity


@dataclass
class CustomerProfile:
    """Comprehensive customer profile with behavioral data"""
    id: str = field(default_factory=lambda: str(uuid4()))
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    
    # Acquisition data
    first_purchase_date: datetime = field(default_factory=datetime.now)
    acquisition_channel: str = "direct"
    acquisition_campaign: Optional[str] = None
    acquisition_cost: float = 0.0
    
    # Purchase history
    purchases: List[Purchase] = field(default_factory=list)
    total_orders: int = 0
    total_spent: float = 0.0
    average_order_value: float = 0.0
    last_purchase_date: Optional[datetime] = None
    
    # Engagement metrics
    email_opens: int = 0
    email_clicks: int = 0
    website_visits: int = 0
    social_interactions: int = 0
    support_tickets: int = 0
    
    # Behavioral analysis
    purchase_frequency_days: float = 0.0
    preferred_categories: List[str] = field(default_factory=list)
    preferred_channels: List[str] = field(default_factory=list)
    price_sensitivity_score: float = 0.5  # 0-1 scale
    brand_loyalty_score: float = 0.5  # 0-1 scale
    
    # Predictive metrics
    lifetime_value: float = 0.0
    predicted_clv: float = 0.0
    churn_probability: float = 0.0
    next_purchase_probability: float = 0.0
    days_until_next_purchase: Optional[int] = None
    
    # Segmentation
    tier: CustomerTier = CustomerTier.BRONZE
    segment: CustomerSegment = CustomerSegment.NEW_CUSTOMER
    behavior_type: Optional[PurchaseBehavior] = None
    
    # Metadata
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    @property
    def customer_age_days(self) -> int:
        """Days since first purchase"""
        return (datetime.now() - self.first_purchase_date).days
    
    @property
    def days_since_last_purchase(self) -> Optional[int]:
        """Days since last purchase"""
        if self.last_purchase_date:
            return (datetime.now() - self.last_purchase_date).days
        return None
    
    @property
    def purchase_recency_score(self) -> float:
        """Recency score (0-1, higher is more recent)"""
        if not self.last_purchase_date:
            return 0.0
        
        days_since = self.days_since_last_purchase or 0
        # Exponential decay with 30-day half-life
        return math.exp(-days_since / 30)
    
    @property
    def purchase_frequency_score(self) -> float:
        """Frequency score (0-1, higher is more frequent)"""
        if self.customer_age_days <= 0 or self.total_orders <= 0:
            return 0.0
        
        # Orders per month
        orders_per_month = self.total_orders / (self.customer_age_days / 30)
        # Normalize to 0-1 scale (cap at 10 orders per month = 1.0)
        return min(1.0, orders_per_month / 10)
    
    @property
    def monetary_score(self) -> float:
        """Monetary score (0-1, higher is more valuable)"""
        if self.total_spent <= 0:
            return 0.0
        
        # Logarithmic scale for monetary value
        # $1000 total spend = 1.0 score
        return min(1.0, math.log10(self.total_spent + 1) / 3)
    
    @property
    def rfm_score(self) -> float:
        """Combined RFM score (0-1)"""
        return (self.purchase_recency_score + self.purchase_frequency_score + self.monetary_score) / 3


@dataclass
class CLVCalculation:
    """Customer Lifetime Value calculation result"""
    customer_id: str = ""
    calculation_date: datetime = field(default_factory=datetime.now)
    
    # Historical CLV
    historical_value: float = 0.0
    
    # Predictive CLV components
    predicted_monthly_revenue: float = 0.0
    predicted_lifetime_months: float = 0.0
    predicted_future_value: float = 0.0
    
    # Total CLV
    total_clv: float = 0.0
    
    # Confidence and risk
    confidence_score: float = 0.0  # 0-1 scale
    risk_factors: List[str] = field(default_factory=list)
    
    # Model details
    model_type: str = "basic"
    model_features: List[str] = field(default_factory=list)
    calculation_method: str = ""


class CustomerAnalytics:
    """
    Advanced Customer Analytics Engine
    
    Provides comprehensive customer analysis including lifetime value calculation,
    churn prediction, segmentation, and behavioral insights.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Customer data
        self.customers: Dict[str, CustomerProfile] = {}
        self.clv_calculations: Dict[str, CLVCalculation] = {}
        
        # Segmentation thresholds
        self.tier_thresholds = {
            CustomerTier.DIAMOND: 2000.0,
            CustomerTier.PLATINUM: 1000.0,
            CustomerTier.GOLD: 500.0,
            CustomerTier.SILVER: 100.0,
            CustomerTier.BRONZE: 0.0
        }
        
        # Analytics configuration
        self.churn_threshold_days = self.config.get('churn_threshold_days', 90)
        self.active_threshold_days = self.config.get('active_threshold_days', 30)
        self.clv_discount_rate = self.config.get('clv_discount_rate', 0.1)  # 10% annual discount
        
        self.logger.info("Customer Analytics initialized")
    
    def add_customer(self, 
                    email: str,
                    first_name: str = "",
                    last_name: str = "",
                    acquisition_channel: str = "direct",
                    acquisition_cost: float = 0.0) -> str:
        """Add a new customer to the system"""
        
        # Check if customer already exists
        existing_customer = next((c for c in self.customers.values() if c.email == email), None)
        if existing_customer:
            return existing_customer.id
        
        customer = CustomerProfile(
            email=email,
            first_name=first_name,
            last_name=last_name,
            acquisition_channel=acquisition_channel,
            acquisition_cost=acquisition_cost
        )
        
        self.customers[customer.id] = customer
        
        self.logger.info(f"Added new customer: {email}")
        return customer.id
    
    def add_purchase(self,
                    customer_id: str,
                    amount: float,
                    product_id: Optional[str] = None,
                    category: str = "",
                    channel: str = "direct",
                    campaign_id: Optional[str] = None) -> str:
        """Add a purchase for a customer"""
        
        customer = self.customers.get(customer_id)
        if not customer:
            raise RevenueError(f"Customer {customer_id} not found")
        
        purchase = Purchase(
            customer_id=customer_id,
            amount=amount,
            product_id=product_id,
            category=category,
            channel=channel,
            campaign_id=campaign_id
        )
        
        # Add to customer's purchase history
        customer.purchases.append(purchase)
        customer.total_orders += 1
        customer.total_spent += amount
        customer.average_order_value = customer.total_spent / customer.total_orders
        customer.last_purchase_date = purchase.timestamp
        customer.updated_at = datetime.now()
        
        # Update behavioral data
        self._update_customer_behavior(customer)
        
        # Recalculate CLV
        self.calculate_customer_clv(customer_id)
        
        self.logger.info(f"Added purchase for customer {customer_id}: ${amount:.2f}")
        return purchase.id
    
    def calculate_customer_clv(self, customer_id: str) -> CLVCalculation:
        """Calculate comprehensive CLV for a customer"""
        
        customer = self.customers.get(customer_id)
        if not customer:
            raise RevenueError(f"Customer {customer_id} not found")
        
        # Historical value
        historical_clv = customer.total_spent
        
        # Predictive components
        predicted_monthly_revenue = self._predict_monthly_revenue(customer)
        predicted_lifetime_months = self._predict_customer_lifetime(customer)
        
        # Calculate future value with discount rate
        monthly_discount_rate = self.clv_discount_rate / 12
        future_value = 0.0
        
        for month in range(1, int(predicted_lifetime_months) + 1):
            monthly_value = predicted_monthly_revenue * (1 - customer.churn_probability) ** month
            discounted_value = monthly_value / ((1 + monthly_discount_rate) ** month)
            future_value += discounted_value
        
        # Total CLV
        total_clv = historical_clv + future_value
        
        # Calculate confidence score
        confidence_factors = []
        
        # Data quality factors
        if customer.total_orders >= 3:
            confidence_factors.append(0.3)
        elif customer.total_orders >= 1:
            confidence_factors.append(0.2)
        else:
            confidence_factors.append(0.1)
        
        # Customer age factor
        if customer.customer_age_days >= 90:
            confidence_factors.append(0.3)
        elif customer.customer_age_days >= 30:
            confidence_factors.append(0.2)
        else:
            confidence_factors.append(0.1)
        
        # Purchase consistency factor
        if customer.purchase_frequency_days > 0 and customer.total_orders > 1:
            consistency = 1.0 / (1.0 + abs(customer.purchase_frequency_days - 30) / 30)
            confidence_factors.append(consistency * 0.4)
        else:
            confidence_factors.append(0.1)
        
        confidence_score = sum(confidence_factors)
        
        # Identify risk factors
        risk_factors = []
        if customer.days_since_last_purchase and customer.days_since_last_purchase > 60:
            risk_factors.append("Long time since last purchase")
        if customer.churn_probability > 0.7:
            risk_factors.append("High churn probability")
        if customer.total_orders == 1:
            risk_factors.append("Single purchase customer")
        if customer.price_sensitivity_score > 0.8:
            risk_factors.append("Highly price sensitive")
        
        # Create CLV calculation
        clv_calc = CLVCalculation(
            customer_id=customer_id,
            historical_value=historical_clv,
            predicted_monthly_revenue=predicted_monthly_revenue,
            predicted_lifetime_months=predicted_lifetime_months,
            predicted_future_value=future_value,
            total_clv=total_clv,
            confidence_score=min(1.0, confidence_score),
            risk_factors=risk_factors,
            model_type="predictive_dcf",  # Discounted Cash Flow
            calculation_method="Monthly revenue prediction with churn probability and discount rate"
        )
        
        # Update customer CLV
        customer.lifetime_value = historical_clv
        customer.predicted_clv = total_clv
        
        # Store calculation
        self.clv_calculations[customer_id] = clv_calc
        
        self.logger.info(f"Calculated CLV for customer {customer_id}: ${total_clv:.2f}")
        return clv_calc
    
    def predict_customer_churn(self, customer_id: str) -> Dict[str, Any]:
        """Predict churn probability for a customer"""
        
        customer = self.customers.get(customer_id)
        if not customer:
            raise RevenueError(f"Customer {customer_id} not found")
        
        # Churn prediction factors
        churn_factors = []
        
        # Recency factor
        days_since_last = customer.days_since_last_purchase or 365
        recency_factor = min(1.0, days_since_last / self.churn_threshold_days)
        churn_factors.append(('recency', recency_factor, 0.4))
        
        # Purchase frequency factor
        if customer.purchase_frequency_days > 0:
            frequency_factor = min(1.0, customer.purchase_frequency_days / 60)
        else:
            frequency_factor = 1.0  # No repeat purchases
        churn_factors.append(('frequency', frequency_factor, 0.3))
        
        # Engagement factor
        if customer.email_opens > 0:
            # Low engagement indicates higher churn risk
            engagement_rate = customer.email_clicks / customer.email_opens
            engagement_factor = 1.0 - engagement_rate
        else:
            engagement_factor = 0.5  # No engagement data
        churn_factors.append(('engagement', engagement_factor, 0.2))
        
        # Monetary factor (low spenders more likely to churn)
        monetary_factor = 1.0 - customer.monetary_score
        churn_factors.append(('monetary', monetary_factor, 0.1))
        
        # Calculate weighted churn probability
        churn_probability = sum(factor * weight for _, factor, weight in churn_factors)
        churn_probability = min(1.0, max(0.0, churn_probability))
        
        # Update customer churn probability
        customer.churn_probability = churn_probability
        
        # Determine risk level
        if churn_probability > 0.7:
            risk_level = "high"
        elif churn_probability > 0.4:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        churn_prediction = {
            'customer_id': customer_id,
            'churn_probability': churn_probability,
            'risk_level': risk_level,
            'factors': [
                {
                    'factor': name,
                    'score': factor,
                    'weight': weight,
                    'contribution': factor * weight
                }
                for name, factor, weight in churn_factors
            ],
            'recommendations': self._get_churn_prevention_recommendations(customer, churn_probability)
        }
        
        return churn_prediction
    
    def segment_customers(self) -> Dict[str, List[str]]:
        """Segment customers based on behavior and value"""
        
        segments = defaultdict(list)
        
        for customer_id, customer in self.customers.items():
            # Update RFM-based segments
            segment = self._determine_customer_segment(customer)
            customer.segment = segment
            segments[segment.value].append(customer_id)
            
            # Update tier based on total spending
            tier = self._determine_customer_tier(customer.total_spent)
            customer.tier = tier
            
            # Update behavior type
            behavior = self._determine_behavior_type(customer)
            customer.behavior_type = behavior
        
        return dict(segments)
    
    def get_customer_insights(self, customer_id: str) -> Dict[str, Any]:
        """Get comprehensive insights for a customer"""
        
        customer = self.customers.get(customer_id)
        if not customer:
            raise RevenueError(f"Customer {customer_id} not found")
        
        # Calculate current CLV if not exists
        if customer_id not in self.clv_calculations:
            self.calculate_customer_clv(customer_id)
        
        clv_calc = self.clv_calculations.get(customer_id)
        churn_prediction = self.predict_customer_churn(customer_id)
        
        # Next purchase prediction
        next_purchase_pred = self._predict_next_purchase(customer)
        
        insights = {
            'customer_id': customer_id,
            'profile': {
                'email': customer.email,
                'tier': customer.tier.value,
                'segment': customer.segment.value,
                'behavior_type': customer.behavior_type.value if customer.behavior_type else None,
                'customer_age_days': customer.customer_age_days,
                'total_orders': customer.total_orders,
                'total_spent': customer.total_spent,
                'average_order_value': customer.average_order_value
            },
            'scores': {
                'rfm_score': customer.rfm_score,
                'recency_score': customer.purchase_recency_score,
                'frequency_score': customer.purchase_frequency_score,
                'monetary_score': customer.monetary_score,
                'loyalty_score': customer.brand_loyalty_score,
                'price_sensitivity': customer.price_sensitivity_score
            },
            'clv': {
                'historical_value': clv_calc.historical_value if clv_calc else 0,
                'predicted_clv': clv_calc.total_clv if clv_calc else 0,
                'confidence': clv_calc.confidence_score if clv_calc else 0,
                'risk_factors': clv_calc.risk_factors if clv_calc else []
            },
            'churn_prediction': churn_prediction,
            'next_purchase': next_purchase_pred,
            'recommendations': self._generate_customer_recommendations(customer)
        }
        
        return insights
    
    def get_portfolio_analytics(self) -> Dict[str, Any]:
        """Get analytics for entire customer portfolio"""
        
        if not self.customers:
            return {'error': 'No customer data available'}
        
        # Segment customers
        segments = self.segment_customers()
        
        # Calculate portfolio metrics
        total_customers = len(self.customers)
        total_clv = sum(c.predicted_clv for c in self.customers.values())
        avg_clv = total_clv / total_customers if total_customers > 0 else 0
        
        # CLV distribution
        clv_values = [c.predicted_clv for c in self.customers.values()]
        clv_percentiles = {
            'p25': np.percentile(clv_values, 25) if clv_values else 0,
            'p50': np.percentile(clv_values, 50) if clv_values else 0,
            'p75': np.percentile(clv_values, 75) if clv_values else 0,
            'p90': np.percentile(clv_values, 90) if clv_values else 0
        }
        
        # Churn risk analysis
        high_risk_customers = sum(1 for c in self.customers.values() if c.churn_probability > 0.7)
        at_risk_revenue = sum(c.predicted_clv for c in self.customers.values() if c.churn_probability > 0.7)
        
        # Customer tiers
        tier_distribution = defaultdict(int)
        tier_revenue = defaultdict(float)
        
        for customer in self.customers.values():
            tier_distribution[customer.tier.value] += 1
            tier_revenue[customer.tier.value] += customer.predicted_clv
        
        analytics = {
            'portfolio_overview': {
                'total_customers': total_customers,
                'total_clv': total_clv,
                'average_clv': avg_clv,
                'clv_percentiles': clv_percentiles
            },
            'segmentation': {
                'segments': {k: len(v) for k, v in segments.items()},
                'segment_percentages': {k: len(v) / total_customers * 100 for k, v in segments.items()}
            },
            'churn_risk': {
                'high_risk_customers': high_risk_customers,
                'high_risk_percentage': high_risk_customers / total_customers * 100,
                'at_risk_revenue': at_risk_revenue,
                'at_risk_revenue_percentage': at_risk_revenue / total_clv * 100 if total_clv > 0 else 0
            },
            'tier_distribution': {
                'counts': dict(tier_distribution),
                'revenue': dict(tier_revenue)
            },
            'recommendations': self._generate_portfolio_recommendations()
        }
        
        return analytics
    
    def _predict_monthly_revenue(self, customer: CustomerProfile) -> float:
        """Predict monthly revenue from a customer"""
        
        if not customer.purchases or customer.customer_age_days <= 0:
            return 0.0
        
        # Calculate historical monthly spend
        months_active = max(1, customer.customer_age_days / 30)
        historical_monthly = customer.total_spent / months_active
        
        # Adjust based on recent activity
        if customer.last_purchase_date:
            days_since = customer.days_since_last_purchase or 0
            recency_adjustment = math.exp(-days_since / 60)  # Decay with 60-day half-life
        else:
            recency_adjustment = 0.1
        
        # Adjust based on purchase frequency
        if customer.purchase_frequency_days > 0:
            frequency_adjustment = min(2.0, 30 / customer.purchase_frequency_days)
        else:
            frequency_adjustment = 0.1
        
        predicted_monthly = historical_monthly * recency_adjustment * frequency_adjustment
        
        return max(0, predicted_monthly)
    
    def _predict_customer_lifetime(self, customer: CustomerProfile) -> float:
        """Predict customer lifetime in months"""
        
        # Base lifetime based on customer behavior
        if customer.total_orders == 1:
            # New customers have uncertain lifetime
            base_lifetime = 12.0  # 1 year default
        else:
            # Estimate based on purchase frequency
            if customer.purchase_frequency_days > 0:
                purchases_per_month = 30 / customer.purchase_frequency_days
                # Customers who purchase more frequently tend to stay longer
                base_lifetime = 6 + (purchases_per_month * 12)
            else:
                base_lifetime = 6.0
        
        # Adjust based on loyalty and engagement
        loyalty_factor = 0.5 + customer.brand_loyalty_score
        engagement_factor = 0.5 + (customer.email_clicks / max(1, customer.email_opens))
        
        adjusted_lifetime = base_lifetime * loyalty_factor * engagement_factor
        
        # Cap at reasonable maximum
        return min(60, max(1, adjusted_lifetime))
    
    def _predict_next_purchase(self, customer: CustomerProfile) -> Dict[str, Any]:
        """Predict next purchase timing and value"""
        
        if not customer.purchases:
            return {
                'probability': 0.0,
                'days_until_next': None,
                'expected_value': 0.0
            }
        
        # Calculate average time between purchases
        if len(customer.purchases) > 1:
            purchase_dates = sorted([p.timestamp for p in customer.purchases])
            intervals = [(purchase_dates[i] - purchase_dates[i-1]).days 
                        for i in range(1, len(purchase_dates))]
            avg_interval = statistics.mean(intervals) if intervals else 30
        else:
            avg_interval = 45  # Default for single-purchase customers
        
        # Days since last purchase
        days_since = customer.days_since_last_purchase or 0
        
        # Probability decreases as time passes beyond average interval
        if days_since <= avg_interval:
            probability = 0.8 - (days_since / avg_interval * 0.3)
        else:
            # Exponential decay after average interval
            probability = 0.5 * math.exp(-(days_since - avg_interval) / avg_interval)
        
        # Adjust for customer behavior
        probability *= customer.brand_loyalty_score
        probability = min(1.0, max(0.0, probability))
        
        # Predict days until next purchase
        if probability > 0.1:
            days_until = max(0, avg_interval - days_since)
        else:
            days_until = None
        
        # Expected purchase value
        expected_value = customer.average_order_value * probability
        
        return {
            'probability': probability,
            'days_until_next': days_until,
            'expected_value': expected_value,
            'confidence': 'high' if len(customer.purchases) > 3 else 'medium' if len(customer.purchases) > 1 else 'low'
        }
    
    def _update_customer_behavior(self, customer: CustomerProfile):
        """Update customer behavioral metrics"""
        
        if not customer.purchases:
            return
        
        # Calculate purchase frequency
        if len(customer.purchases) > 1:
            purchase_dates = sorted([p.timestamp for p in customer.purchases])
            intervals = [(purchase_dates[i] - purchase_dates[i-1]).days 
                        for i in range(1, len(purchase_dates))]
            customer.purchase_frequency_days = statistics.mean(intervals)
        
        # Preferred categories
        category_counts = defaultdict(int)
        for purchase in customer.purchases:
            if purchase.category:
                category_counts[purchase.category] += 1
        
        if category_counts:
            sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
            customer.preferred_categories = [cat for cat, _ in sorted_categories[:3]]
        
        # Preferred channels
        channel_counts = defaultdict(int)
        for purchase in customer.purchases:
            channel_counts[purchase.channel] += 1
        
        if channel_counts:
            sorted_channels = sorted(channel_counts.items(), key=lambda x: x[1], reverse=True)
            customer.preferred_channels = [ch for ch, _ in sorted_channels[:3]]
        
        # Price sensitivity (based on discount usage)
        discounted_purchases = [p for p in customer.purchases if p.discount_applied > 0]
        if customer.purchases:
            discount_ratio = len(discounted_purchases) / len(customer.purchases)
            customer.price_sensitivity_score = min(1.0, discount_ratio * 2)  # Scale to 0-1
        
        # Brand loyalty (based on repeat purchases and time span)
        if customer.total_orders > 1:
            time_span_months = customer.customer_age_days / 30
            loyalty_base = min(1.0, customer.total_orders / 10)  # Base loyalty from order count
            consistency = min(1.0, time_span_months / 12)  # Consistency over time
            customer.brand_loyalty_score = (loyalty_base + consistency) / 2
    
    def _determine_customer_segment(self, customer: CustomerProfile) -> CustomerSegment:
        """Determine customer segment based on RFM and behavior"""
        
        rfm_score = customer.rfm_score
        days_since_last = customer.days_since_last_purchase or 365
        
        if customer.total_orders == 0:
            return CustomerSegment.NEW_CUSTOMER
        elif rfm_score > 0.8:
            return CustomerSegment.VIP
        elif days_since_last > self.churn_threshold_days:
            return CustomerSegment.CHURNED
        elif days_since_last > self.active_threshold_days:
            return CustomerSegment.AT_RISK
        elif customer.price_sensitivity_score > 0.7:
            return CustomerSegment.PRICE_SENSITIVE
        elif customer.brand_loyalty_score > 0.7:
            return CustomerSegment.LOYAL
        elif customer.total_orders >= 3:
            return CustomerSegment.ACTIVE_CUSTOMER
        else:
            return CustomerSegment.OCCASIONAL
    
    def _determine_customer_tier(self, total_spent: float) -> CustomerTier:
        """Determine customer tier based on total spending"""
        
        for tier, threshold in self.tier_thresholds.items():
            if total_spent >= threshold:
                return tier
        
        return CustomerTier.BRONZE
    
    def _determine_behavior_type(self, customer: CustomerProfile) -> Optional[PurchaseBehavior]:
        """Determine customer behavior type"""
        
        if not customer.purchases:
            return None
        
        # Analyze purchase patterns
        purchase_amounts = [p.amount for p in customer.purchases]
        avg_amount = statistics.mean(purchase_amounts)
        
        # Check for bulk purchases
        large_purchases = [p for p in customer.purchases if p.quantity > 5]
        if len(large_purchases) / len(customer.purchases) > 0.5:
            return PurchaseBehavior.BULK_BUYER
        
        # Check for premium purchases
        if avg_amount > 200:  # Configurable threshold
            return PurchaseBehavior.PREMIUM_BUYER
        
        # Check for bargain hunting (high discount usage)
        if customer.price_sensitivity_score > 0.8:
            return PurchaseBehavior.BARGAIN_HUNTER
        
        # Check for impulse buying (quick purchases)
        # This would require additional data about time from first visit to purchase
        
        # Check for seasonal patterns
        if len(customer.purchases) > 4:
            months = [p.timestamp.month for p in customer.purchases]
            month_counts = defaultdict(int)
            for month in months:
                month_counts[month] += 1
            
            # If most purchases are in 2-3 months, consider seasonal
            max_month_purchases = max(month_counts.values())
            if max_month_purchases / len(customer.purchases) > 0.6:
                return PurchaseBehavior.SEASONAL
        
        # Default to researcher if none of the above patterns match
        return PurchaseBehavior.RESEARCHER
    
    def _get_churn_prevention_recommendations(self, 
                                           customer: CustomerProfile, 
                                           churn_probability: float) -> List[str]:
        """Generate churn prevention recommendations"""
        
        recommendations = []
        
        if churn_probability > 0.7:
            recommendations.extend([
                "Immediate intervention required - contact customer directly",
                "Offer special discount or loyalty reward",
                "Send personalized re-engagement campaign"
            ])
        elif churn_probability > 0.4:
            recommendations.extend([
                "Include in win-back email campaign",
                "Offer product recommendations based on purchase history",
                "Send exclusive early access to new products"
            ])
        
        # Specific recommendations based on customer behavior
        if customer.days_since_last_purchase and customer.days_since_last_purchase > 60:
            recommendations.append("Focus on re-activation campaigns")
        
        if customer.email_opens == 0:
            recommendations.append("Try different communication channels (SMS, direct mail)")
        
        if customer.price_sensitivity_score > 0.7:
            recommendations.append("Emphasize value and offer price-based incentives")
        
        return recommendations
    
    def _generate_customer_recommendations(self, customer: CustomerProfile) -> List[str]:
        """Generate general recommendations for a customer"""
        
        recommendations = []
        
        # Tier-based recommendations
        if customer.tier == CustomerTier.DIAMOND:
            recommendations.append("Provide VIP treatment and exclusive access")
        elif customer.tier == CustomerTier.BRONZE:
            recommendations.append("Focus on increasing purchase frequency")
        
        # Segment-based recommendations
        if customer.segment == CustomerSegment.VIP:
            recommendations.append("Offer premium products and personalized service")
        elif customer.segment == CustomerSegment.PRICE_SENSITIVE:
            recommendations.append("Send targeted promotions and discount offers")
        elif customer.segment == CustomerSegment.AT_RISK:
            recommendations.append("Implement retention campaign immediately")
        
        # Behavior-based recommendations
        if customer.behavior_type == PurchaseBehavior.BULK_BUYER:
            recommendations.append("Offer volume discounts and bulk packages")
        elif customer.behavior_type == PurchaseBehavior.PREMIUM_BUYER:
            recommendations.append("Showcase premium and luxury product lines")
        
        return recommendations
    
    def _generate_portfolio_recommendations(self) -> List[str]:
        """Generate portfolio-level recommendations"""
        
        recommendations = []
        
        if not self.customers:
            return ["No customer data available for recommendations"]
        
        # Analyze portfolio composition
        high_value_customers = sum(1 for c in self.customers.values() if c.tier in [CustomerTier.DIAMOND, CustomerTier.PLATINUM])
        total_customers = len(self.customers)
        high_value_ratio = high_value_customers / total_customers
        
        if high_value_ratio < 0.1:
            recommendations.append("Focus on upgrading existing customers to higher tiers")
            recommendations.append("Develop premium product offerings")
        
        # Churn analysis
        high_churn_risk = sum(1 for c in self.customers.values() if c.churn_probability > 0.7)
        if high_churn_risk > total_customers * 0.15:
            recommendations.append("Implement comprehensive churn prevention program")
            recommendations.append("Review customer satisfaction and product quality")
        
        # Segmentation analysis
        segments = self.segment_customers()
        new_customers = len(segments.get(CustomerSegment.NEW_CUSTOMER.value, []))
        
        if new_customers > total_customers * 0.4:
            recommendations.append("Focus on customer onboarding and activation")
            recommendations.append("Develop new customer welcome campaigns")
        
        return recommendations