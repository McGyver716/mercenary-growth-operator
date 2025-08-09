"""
Subscription Management System - Automated recurring billing and retention.

This module implements a comprehensive subscription management system with
automated billing, dunning management, churn prediction, retention campaigns,
and revenue recognition for recurring revenue optimization.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
import json
from collections import defaultdict

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, ValidationError


class SubscriptionStatus(Enum):
    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"
    PAUSED = "paused"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"


class BillingCycle(Enum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    SEMI_ANNUAL = "semi_annual"
    ANNUAL = "annual"
    WEEKLY = "weekly"
    BIENNIAL = "biennial"


class PaymentStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    DISPUTED = "disputed"
    CANCELED = "canceled"


class DunningStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    EXHAUSTED = "exhausted"
    RESOLVED = "resolved"


class RetentionCampaignType(Enum):
    WINBACK = "winback"
    PAUSE_PREVENTION = "pause_prevention"
    UPGRADE_INCENTIVE = "upgrade_incentive"
    LOYALTY_REWARD = "loyalty_reward"
    PRICE_LOCK = "price_lock"


@dataclass
class SubscriptionPlan:
    """Subscription plan configuration"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    
    # Pricing
    price: float = 0.0
    currency: str = "USD"
    billing_cycle: BillingCycle = BillingCycle.MONTHLY
    setup_fee: float = 0.0
    
    # Features and limits
    features: List[str] = field(default_factory=list)
    limits: Dict[str, Any] = field(default_factory=dict)
    
    # Trial configuration
    trial_period_days: int = 0
    trial_requires_payment_method: bool = True
    
    # Plan settings
    is_active: bool = True
    is_public: bool = True
    max_subscribers: Optional[int] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    @property
    def monthly_equivalent_price(self) -> float:
        """Convert price to monthly equivalent for comparison"""
        if self.billing_cycle == BillingCycle.WEEKLY:
            return self.price * 4.33  # Average weeks per month
        elif self.billing_cycle == BillingCycle.MONTHLY:
            return self.price
        elif self.billing_cycle == BillingCycle.QUARTERLY:
            return self.price / 3
        elif self.billing_cycle == BillingCycle.SEMI_ANNUAL:
            return self.price / 6
        elif self.billing_cycle == BillingCycle.ANNUAL:
            return self.price / 12
        elif self.billing_cycle == BillingCycle.BIENNIAL:
            return self.price / 24
        return self.price


@dataclass
class Subscription:
    """Individual subscription record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    customer_id: str = ""
    plan_id: str = ""
    
    # Status and lifecycle
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    current_period_start: datetime = field(default_factory=datetime.now)
    current_period_end: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))
    
    # Billing
    amount: float = 0.0
    currency: str = "USD"
    billing_cycle: BillingCycle = BillingCycle.MONTHLY
    
    # Trial
    trial_start: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    
    # Payment
    payment_method_id: Optional[str] = None
    next_billing_date: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))
    
    # Customization
    custom_price: Optional[float] = None  # Override plan price
    discount_amount: float = 0.0
    tax_rate: float = 0.0
    
    # Lifecycle tracking
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None
    canceled_at: Optional[datetime] = None
    paused_at: Optional[datetime] = None
    
    # Metrics
    total_paid: float = 0.0
    failed_charges: int = 0
    successful_charges: int = 0
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    @property
    def is_trial(self) -> bool:
        """Check if subscription is currently in trial"""
        if not self.trial_end:
            return False
        return datetime.now() < self.trial_end
    
    @property
    def days_until_next_billing(self) -> int:
        """Days until next billing date"""
        return (self.next_billing_date - datetime.now()).days
    
    @property
    def lifetime_months(self) -> float:
        """Subscription lifetime in months"""
        end_date = self.ended_at or datetime.now()
        return (end_date - self.started_at).days / 30.44  # Average days per month


@dataclass
class Invoice:
    """Subscription invoice record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    subscription_id: str = ""
    customer_id: str = ""
    
    # Invoice details
    amount_due: float = 0.0
    amount_paid: float = 0.0
    amount_remaining: float = 0.0
    subtotal: float = 0.0
    tax: float = 0.0
    total: float = 0.0
    
    # Status and timing
    status: PaymentStatus = PaymentStatus.PENDING
    due_date: datetime = field(default_factory=datetime.now)
    period_start: datetime = field(default_factory=datetime.now)
    period_end: datetime = field(default_factory=datetime.now)
    
    # Payment
    payment_attempt_count: int = 0
    payment_attempted_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    
    # Line items
    line_items: List[Dict[str, Any]] = field(default_factory=list)
    
    # Metadata
    invoice_number: str = field(default_factory=lambda: f"INV-{str(uuid4())[:8].upper()}")
    created_at: datetime = field(default_factory=datetime.now)
    
    @property
    def is_overdue(self) -> bool:
        """Check if invoice is overdue"""
        return self.status == PaymentStatus.PENDING and datetime.now() > self.due_date


@dataclass
class DunningCampaign:
    """Dunning campaign for failed payments"""
    id: str = field(default_factory=lambda: str(uuid4()))
    subscription_id: str = ""
    customer_id: str = ""
    
    # Campaign configuration
    status: DunningStatus = DunningStatus.ACTIVE
    max_attempts: int = 3
    current_attempt: int = 0
    
    # Timing
    started_at: datetime = field(default_factory=datetime.now)
    next_attempt_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=1))
    completed_at: Optional[datetime] = None
    
    # Results
    was_successful: bool = False
    final_outcome: str = ""  # recovered, canceled, exhausted
    
    @property
    def is_exhausted(self) -> bool:
        """Check if all retry attempts have been exhausted"""
        return self.current_attempt >= self.max_attempts


@dataclass
class RetentionCampaign:
    """Customer retention campaign"""
    id: str = field(default_factory=lambda: str(uuid4()))
    customer_id: str = ""
    subscription_id: str = ""
    
    # Campaign details
    campaign_type: RetentionCampaignType = RetentionCampaignType.WINBACK
    name: str = ""
    description: str = ""
    
    # Trigger conditions
    trigger_event: str = ""  # cancellation, pause, failed_payment, etc.
    churn_probability_threshold: float = 0.7
    
    # Offer details
    discount_percentage: float = 0.0
    discount_amount: float = 0.0
    discount_duration_months: int = 3
    free_months: int = 0
    
    # Campaign status
    is_active: bool = True
    sent_at: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    accepted: bool = False
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))


class ChurnPredictor:
    """Predict customer churn probability"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.ChurnPredictor")
    
    def predict_churn_probability(self, 
                                subscription: Subscription,
                                recent_invoices: List[Invoice],
                                customer_profile: Dict[str, Any]) -> float:
        """Predict churn probability for a subscription"""
        
        churn_factors = []
        
        # Payment behavior factor
        if recent_invoices:
            failed_payments = len([inv for inv in recent_invoices if inv.status == PaymentStatus.FAILED])
            payment_factor = min(1.0, failed_payments / len(recent_invoices))
            churn_factors.append(('payment_issues', payment_factor, 0.3))
        
        # Subscription age factor (new customers more likely to churn)
        age_months = subscription.lifetime_months
        if age_months < 1:
            age_factor = 0.6  # High churn for very new customers
        elif age_months < 3:
            age_factor = 0.4  # Moderate churn for new customers
        elif age_months < 12:
            age_factor = 0.2  # Lower churn for established customers
        else:
            age_factor = 0.1  # Very low churn for long-term customers
        
        churn_factors.append(('subscription_age', age_factor, 0.25))
        
        # Usage/engagement factor
        engagement_score = customer_profile.get('engagement_score', 0.5)
        engagement_factor = 1.0 - engagement_score
        churn_factors.append(('engagement', engagement_factor, 0.2))
        
        # Support ticket factor
        support_tickets = customer_profile.get('support_tickets', 0)
        if support_tickets > 5:
            support_factor = 0.7
        elif support_tickets > 2:
            support_factor = 0.4
        elif support_tickets > 0:
            support_factor = 0.2
        else:
            support_factor = 0.1
        
        churn_factors.append(('support_issues', support_factor, 0.15))
        
        # Price sensitivity factor
        price_changes = customer_profile.get('price_change_sensitivity', 0.3)
        churn_factors.append(('price_sensitivity', price_changes, 0.1))
        
        # Calculate weighted churn probability
        churn_probability = sum(factor * weight for _, factor, weight in churn_factors)
        
        return min(1.0, max(0.0, churn_probability))


class SubscriptionSystem:
    """
    Comprehensive Subscription Management System
    
    Manages recurring billing, subscription lifecycle, dunning campaigns,
    churn prediction, and retention strategies for maximizing MRR.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Components
        self.churn_predictor = ChurnPredictor()
        
        # Data storage
        self.plans: Dict[str, SubscriptionPlan] = {}
        self.subscriptions: Dict[str, Subscription] = {}
        self.invoices: List[Invoice] = []
        self.dunning_campaigns: List[DunningCampaign] = []
        self.retention_campaigns: List[RetentionCampaign] = []
        
        # Configuration
        self.grace_period_days = self.config.get('grace_period_days', 3)
        self.max_dunning_attempts = self.config.get('max_dunning_attempts', 3)
        self.trial_conversion_rate_target = self.config.get('trial_conversion_rate_target', 0.15)
        
        # Initialize default plans
        self._initialize_default_plans()
        
        self.logger.info("Subscription System initialized")
    
    def create_plan(self,
                   name: str,
                   price: float,
                   billing_cycle: BillingCycle = BillingCycle.MONTHLY,
                   description: str = "",
                   features: List[str] = None,
                   trial_period_days: int = 0) -> str:
        """Create a new subscription plan"""
        
        plan = SubscriptionPlan(
            name=name,
            description=description,
            price=price,
            billing_cycle=billing_cycle,
            features=features or [],
            trial_period_days=trial_period_days
        )
        
        self.plans[plan.id] = plan
        
        self.logger.info(f"Created subscription plan: {name} at ${price:.2f}/{billing_cycle.value}")
        return plan.id
    
    def create_subscription(self,
                          customer_id: str,
                          plan_id: str,
                          payment_method_id: Optional[str] = None,
                          trial_period_override: Optional[int] = None,
                          custom_price: Optional[float] = None) -> str:
        """Create a new subscription"""
        
        plan = self.plans.get(plan_id)
        if not plan:
            raise ValidationError(f"Plan {plan_id} not found")
        
        if not plan.is_active:
            raise ValidationError(f"Plan {plan_id} is not active")
        
        # Check subscriber limits
        if plan.max_subscribers:
            active_subs = len([s for s in self.subscriptions.values() 
                             if s.plan_id == plan_id and s.status == SubscriptionStatus.ACTIVE])
            if active_subs >= plan.max_subscribers:
                raise ValidationError(f"Plan {plan_id} has reached maximum subscribers")
        
        # Calculate billing dates
        now = datetime.now()
        trial_days = trial_period_override if trial_period_override is not None else plan.trial_period_days
        
        if trial_days > 0:
            trial_start = now
            trial_end = now + timedelta(days=trial_days)
            first_billing_date = trial_end
            status = SubscriptionStatus.TRIALING
        else:
            trial_start = None
            trial_end = None
            first_billing_date = now
            status = SubscriptionStatus.ACTIVE
        
        # Calculate period end based on billing cycle
        if plan.billing_cycle == BillingCycle.WEEKLY:
            period_end = first_billing_date + timedelta(weeks=1)
        elif plan.billing_cycle == BillingCycle.MONTHLY:
            period_end = first_billing_date + timedelta(days=30)
        elif plan.billing_cycle == BillingCycle.QUARTERLY:
            period_end = first_billing_date + timedelta(days=90)
        elif plan.billing_cycle == BillingCycle.SEMI_ANNUAL:
            period_end = first_billing_date + timedelta(days=180)
        elif plan.billing_cycle == BillingCycle.ANNUAL:
            period_end = first_billing_date + timedelta(days=365)
        elif plan.billing_cycle == BillingCycle.BIENNIAL:
            period_end = first_billing_date + timedelta(days=730)
        else:
            period_end = first_billing_date + timedelta(days=30)
        
        subscription = Subscription(
            customer_id=customer_id,
            plan_id=plan_id,
            status=status,
            current_period_start=first_billing_date,
            current_period_end=period_end,
            amount=custom_price if custom_price is not None else plan.price,
            currency=plan.currency,
            billing_cycle=plan.billing_cycle,
            trial_start=trial_start,
            trial_end=trial_end,
            payment_method_id=payment_method_id,
            next_billing_date=first_billing_date,
            custom_price=custom_price
        )
        
        self.subscriptions[subscription.id] = subscription
        
        # Create initial invoice if not in trial
        if status == SubscriptionStatus.ACTIVE:
            self._create_invoice(subscription)
        
        self.logger.info(f"Created subscription for customer {customer_id}: {plan.name}")
        return subscription.id
    
    def cancel_subscription(self, 
                          subscription_id: str,
                          immediate: bool = False,
                          reason: str = "",
                          refund_unused: bool = False) -> bool:
        """Cancel a subscription"""
        
        subscription = self.subscriptions.get(subscription_id)
        if not subscription:
            raise ValidationError(f"Subscription {subscription_id} not found")
        
        if subscription.status == SubscriptionStatus.CANCELED:
            return True  # Already canceled
        
        now = datetime.now()
        
        if immediate:
            subscription.status = SubscriptionStatus.CANCELED
            subscription.ended_at = now
            subscription.canceled_at = now
        else:
            # Cancel at end of current period
            subscription.status = SubscriptionStatus.CANCELED
            subscription.canceled_at = now
            subscription.ended_at = subscription.current_period_end
        
        subscription.updated_at = now
        
        # Trigger retention campaign if appropriate
        self._trigger_retention_campaign(subscription, "cancellation")
        
        self.logger.info(f"Canceled subscription {subscription_id} ({'immediate' if immediate else 'end of period'})")
        return True
    
    def pause_subscription(self, 
                         subscription_id: str,
                         pause_duration_days: Optional[int] = None) -> bool:
        """Pause a subscription"""
        
        subscription = self.subscriptions.get(subscription_id)
        if not subscription:
            raise ValidationError(f"Subscription {subscription_id} not found")
        
        if subscription.status != SubscriptionStatus.ACTIVE:
            raise ValidationError(f"Can only pause active subscriptions")
        
        subscription.status = SubscriptionStatus.PAUSED
        subscription.paused_at = datetime.now()
        subscription.updated_at = datetime.now()
        
        # Extend billing date by pause duration
        if pause_duration_days:
            subscription.next_billing_date += timedelta(days=pause_duration_days)
            subscription.current_period_end += timedelta(days=pause_duration_days)
        
        self.logger.info(f"Paused subscription {subscription_id}")
        return True
    
    def resume_subscription(self, subscription_id: str) -> bool:
        """Resume a paused subscription"""
        
        subscription = self.subscriptions.get(subscription_id)
        if not subscription:
            raise ValidationError(f"Subscription {subscription_id} not found")
        
        if subscription.status != SubscriptionStatus.PAUSED:
            raise ValidationError(f"Can only resume paused subscriptions")
        
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.paused_at = None
        subscription.updated_at = datetime.now()
        
        self.logger.info(f"Resumed subscription {subscription_id}")
        return True
    
    def process_billing_cycle(self) -> Dict[str, Any]:
        """Process billing for all active subscriptions"""
        
        billing_results = {
            'processed_at': datetime.now().isoformat(),
            'subscriptions_processed': 0,
            'invoices_created': 0,
            'successful_charges': 0,
            'failed_charges': 0,
            'total_revenue': 0.0,
            'results': []
        }
        
        now = datetime.now()
        
        # Find subscriptions ready for billing
        ready_for_billing = [
            sub for sub in self.subscriptions.values()
            if sub.status in [SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]
            and sub.next_billing_date <= now
        ]
        
        for subscription in ready_for_billing:
            billing_result = self._process_subscription_billing(subscription)
            billing_results['results'].append(billing_result)
            billing_results['subscriptions_processed'] += 1
            
            if billing_result['invoice_created']:
                billing_results['invoices_created'] += 1
            
            if billing_result['payment_successful']:
                billing_results['successful_charges'] += 1
                billing_results['total_revenue'] += billing_result['amount']
            else:
                billing_results['failed_charges'] += 1
        
        self.logger.info(f"Billing cycle processed: {billing_results['subscriptions_processed']} subscriptions")
        return billing_results
    
    def handle_failed_payment(self, invoice_id: str) -> str:
        """Handle a failed payment and initiate dunning process"""
        
        invoice = next((inv for inv in self.invoices if inv.id == invoice_id), None)
        if not invoice:
            raise ValidationError(f"Invoice {invoice_id} not found")
        
        invoice.status = PaymentStatus.FAILED
        invoice.payment_attempt_count += 1
        invoice.payment_attempted_at = datetime.now()
        
        subscription = self.subscriptions.get(invoice.subscription_id)
        if subscription:
            subscription.failed_charges += 1
            subscription.status = SubscriptionStatus.PAST_DUE
        
        # Start or continue dunning campaign
        existing_campaign = next((c for c in self.dunning_campaigns 
                                if c.subscription_id == invoice.subscription_id 
                                and c.status == DunningStatus.ACTIVE), None)
        
        if existing_campaign:
            # Continue existing campaign
            existing_campaign.current_attempt += 1
            existing_campaign.next_attempt_at = datetime.now() + timedelta(days=2)  # Wait 2 days
            
            if existing_campaign.is_exhausted:
                existing_campaign.status = DunningStatus.EXHAUSTED
                existing_campaign.completed_at = datetime.now()
                existing_campaign.final_outcome = "exhausted"
                
                # Cancel subscription after exhausting dunning attempts
                if subscription:
                    self.cancel_subscription(subscription.id, immediate=True, reason="Payment failed - dunning exhausted")
            
            campaign_id = existing_campaign.id
        else:
            # Start new dunning campaign
            campaign = DunningCampaign(
                subscription_id=invoice.subscription_id,
                customer_id=invoice.customer_id,
                current_attempt=1,
                max_attempts=self.max_dunning_attempts
            )
            
            self.dunning_campaigns.append(campaign)
            campaign_id = campaign.id
        
        self.logger.info(f"Initiated dunning process for failed payment {invoice_id}")
        return campaign_id
    
    def predict_churn_for_customer(self, 
                                 customer_id: str,
                                 subscription_id: Optional[str] = None) -> Dict[str, Any]:
        """Predict churn probability for a customer"""
        
        # Find customer's subscription
        if subscription_id:
            subscription = self.subscriptions.get(subscription_id)
        else:
            subscription = next((s for s in self.subscriptions.values() 
                              if s.customer_id == customer_id 
                              and s.status == SubscriptionStatus.ACTIVE), None)
        
        if not subscription:
            return {'error': 'No active subscription found for customer'}
        
        # Get recent invoices
        recent_invoices = [
            inv for inv in self.invoices
            if inv.customer_id == customer_id
            and (datetime.now() - inv.created_at).days <= 90
        ]
        
        # Mock customer profile (in real implementation, would come from customer analytics)
        customer_profile = {
            'engagement_score': 0.6,  # Would be calculated from usage data
            'support_tickets': 1,
            'price_change_sensitivity': 0.3
        }
        
        churn_probability = self.churn_predictor.predict_churn_probability(
            subscription, recent_invoices, customer_profile
        )
        
        # Determine risk level
        if churn_probability > 0.7:
            risk_level = "high"
            recommendations = [
                "Immediate outreach with retention offer",
                "Consider discount or pause option",
                "Schedule customer success call"
            ]
        elif churn_probability > 0.4:
            risk_level = "medium"
            recommendations = [
                "Send engagement survey",
                "Offer product training or support",
                "Monitor usage closely"
            ]
        else:
            risk_level = "low"
            recommendations = [
                "Continue regular engagement",
                "Consider upsell opportunities"
            ]
        
        return {
            'customer_id': customer_id,
            'subscription_id': subscription.id,
            'churn_probability': churn_probability,
            'risk_level': risk_level,
            'factors': {
                'subscription_age_months': subscription.lifetime_months,
                'recent_failed_payments': len([inv for inv in recent_invoices if inv.status == PaymentStatus.FAILED]),
                'payment_success_rate': subscription.successful_charges / max(1, subscription.successful_charges + subscription.failed_charges)
            },
            'recommendations': recommendations
        }
    
    def get_subscription_analytics(self) -> Dict[str, Any]:
        """Get comprehensive subscription analytics"""
        
        active_subscriptions = [s for s in self.subscriptions.values() if s.status == SubscriptionStatus.ACTIVE]
        trial_subscriptions = [s for s in self.subscriptions.values() if s.status == SubscriptionStatus.TRIALING]
        canceled_subscriptions = [s for s in self.subscriptions.values() if s.status == SubscriptionStatus.CANCELED]
        
        # Calculate MRR (Monthly Recurring Revenue)
        mrr = 0.0
        for subscription in active_subscriptions:
            plan = self.plans.get(subscription.plan_id)
            if plan:
                mrr += plan.monthly_equivalent_price
        
        # Calculate churn rate (monthly)
        month_ago = datetime.now() - timedelta(days=30)
        subscriptions_at_start = len([s for s in self.subscriptions.values() 
                                    if s.started_at <= month_ago 
                                    and (s.ended_at is None or s.ended_at > month_ago)])
        
        churned_this_month = len([s for s in canceled_subscriptions 
                                if s.canceled_at and s.canceled_at >= month_ago])
        
        churn_rate = (churned_this_month / subscriptions_at_start * 100) if subscriptions_at_start > 0 else 0
        
        # Calculate LTV (Lifetime Value)
        completed_subscriptions = [s for s in canceled_subscriptions if s.total_paid > 0]
        avg_ltv = statistics.mean([s.total_paid for s in completed_subscriptions]) if completed_subscriptions else 0
        
        # Trial conversion rate
        converted_trials = len([s for s in self.subscriptions.values() 
                              if s.trial_end and s.status == SubscriptionStatus.ACTIVE])
        total_trials = len([s for s in self.subscriptions.values() if s.trial_end])
        trial_conversion_rate = (converted_trials / total_trials * 100) if total_trials > 0 else 0
        
        analytics = {
            'overview': {
                'total_subscriptions': len(self.subscriptions),
                'active_subscriptions': len(active_subscriptions),
                'trial_subscriptions': len(trial_subscriptions),
                'canceled_subscriptions': len(canceled_subscriptions),
                'monthly_recurring_revenue': mrr,
                'annual_recurring_revenue': mrr * 12
            },
            'health_metrics': {
                'churn_rate_monthly': churn_rate,
                'trial_conversion_rate': trial_conversion_rate,
                'average_customer_lifetime_value': avg_ltv,
                'revenue_retention_rate': self._calculate_revenue_retention_rate()
            },
            'plan_performance': self._get_plan_performance_analytics(),
            'billing_metrics': {
                'pending_invoices': len([inv for inv in self.invoices if inv.status == PaymentStatus.PENDING]),
                'failed_invoices': len([inv for inv in self.invoices if inv.status == PaymentStatus.FAILED]),
                'payment_success_rate': self._calculate_payment_success_rate()
            },
            'dunning_metrics': {
                'active_dunning_campaigns': len([c for c in self.dunning_campaigns if c.status == DunningStatus.ACTIVE]),
                'dunning_recovery_rate': self._calculate_dunning_recovery_rate()
            }
        }
        
        return analytics
    
    def _initialize_default_plans(self):
        """Initialize default subscription plans"""
        
        default_plans = [
            {
                'name': 'Basic',
                'price': 9.99,
                'billing_cycle': BillingCycle.MONTHLY,
                'features': ['Basic features', 'Email support'],
                'trial_period_days': 7
            },
            {
                'name': 'Pro',
                'price': 29.99,
                'billing_cycle': BillingCycle.MONTHLY,
                'features': ['All Basic features', 'Advanced analytics', 'Priority support'],
                'trial_period_days': 14
            },
            {
                'name': 'Enterprise',
                'price': 99.99,
                'billing_cycle': BillingCycle.MONTHLY,
                'features': ['All Pro features', 'Custom integrations', 'Dedicated support'],
                'trial_period_days': 30
            }
        ]
        
        for plan_config in default_plans:
            plan = SubscriptionPlan(
                name=plan_config['name'],
                price=plan_config['price'],
                billing_cycle=plan_config['billing_cycle'],
                features=plan_config['features'],
                trial_period_days=plan_config['trial_period_days']
            )
            self.plans[plan.id] = plan
    
    def _create_invoice(self, subscription: Subscription) -> str:
        """Create an invoice for a subscription"""
        
        plan = self.plans.get(subscription.plan_id)
        if not plan:
            raise ValidationError(f"Plan {subscription.plan_id} not found")
        
        amount = subscription.custom_price if subscription.custom_price is not None else subscription.amount
        subtotal = amount - subscription.discount_amount
        tax = subtotal * subscription.tax_rate
        total = subtotal + tax
        
        invoice = Invoice(
            subscription_id=subscription.id,
            customer_id=subscription.customer_id,
            amount_due=total,
            amount_remaining=total,
            subtotal=subtotal,
            tax=tax,
            total=total,
            due_date=subscription.next_billing_date,
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end,
            line_items=[{
                'description': f"{plan.name} - {plan.billing_cycle.value}",
                'amount': amount,
                'period_start': subscription.current_period_start.isoformat(),
                'period_end': subscription.current_period_end.isoformat()
            }]
        )
        
        self.invoices.append(invoice)
        return invoice.id
    
    def _process_subscription_billing(self, subscription: Subscription) -> Dict[str, Any]:
        """Process billing for a single subscription"""
        
        result = {
            'subscription_id': subscription.id,
            'customer_id': subscription.customer_id,
            'invoice_created': False,
            'payment_successful': False,
            'amount': 0.0,
            'error': None
        }
        
        try:
            # Create invoice
            invoice_id = self._create_invoice(subscription)
            result['invoice_created'] = True
            result['invoice_id'] = invoice_id
            
            # Simulate payment processing
            payment_successful = self._simulate_payment_processing(subscription)
            
            if payment_successful:
                # Payment succeeded
                invoice = next(inv for inv in self.invoices if inv.id == invoice_id)
                invoice.status = PaymentStatus.PAID
                invoice.paid_at = datetime.now()
                invoice.amount_paid = invoice.total
                invoice.amount_remaining = 0.0
                
                subscription.successful_charges += 1
                subscription.total_paid += invoice.total
                subscription.status = SubscriptionStatus.ACTIVE
                
                # Update billing period
                self._advance_subscription_period(subscription)
                
                result['payment_successful'] = True
                result['amount'] = invoice.total
                
            else:
                # Payment failed
                self.handle_failed_payment(invoice_id)
                result['error'] = 'Payment processing failed'
            
        except Exception as e:
            result['error'] = str(e)
            self.logger.error(f"Error processing billing for subscription {subscription.id}: {e}")
        
        return result
    
    def _simulate_payment_processing(self, subscription: Subscription) -> bool:
        """Simulate payment processing (90% success rate)"""
        import random
        
        # Higher failure rate for subscriptions with previous failures
        base_success_rate = 0.90
        failure_penalty = subscription.failed_charges * 0.05
        success_rate = max(0.1, base_success_rate - failure_penalty)
        
        return random.random() < success_rate
    
    def _advance_subscription_period(self, subscription: Subscription):
        """Advance subscription to next billing period"""
        
        plan = self.plans.get(subscription.plan_id)
        if not plan:
            return
        
        # Update period dates
        subscription.current_period_start = subscription.current_period_end
        
        if plan.billing_cycle == BillingCycle.WEEKLY:
            subscription.current_period_end += timedelta(weeks=1)
            subscription.next_billing_date += timedelta(weeks=1)
        elif plan.billing_cycle == BillingCycle.MONTHLY:
            subscription.current_period_end += timedelta(days=30)
            subscription.next_billing_date += timedelta(days=30)
        elif plan.billing_cycle == BillingCycle.QUARTERLY:
            subscription.current_period_end += timedelta(days=90)
            subscription.next_billing_date += timedelta(days=90)
        elif plan.billing_cycle == BillingCycle.SEMI_ANNUAL:
            subscription.current_period_end += timedelta(days=180)
            subscription.next_billing_date += timedelta(days=180)
        elif plan.billing_cycle == BillingCycle.ANNUAL:
            subscription.current_period_end += timedelta(days=365)
            subscription.next_billing_date += timedelta(days=365)
        elif plan.billing_cycle == BillingCycle.BIENNIAL:
            subscription.current_period_end += timedelta(days=730)
            subscription.next_billing_date += timedelta(days=730)
        
        subscription.updated_at = datetime.now()
    
    def _trigger_retention_campaign(self, subscription: Subscription, trigger_event: str):
        """Trigger appropriate retention campaign"""
        
        # Predict churn probability
        churn_analysis = self.predict_churn_for_customer(subscription.customer_id, subscription.id)
        
        if churn_analysis.get('churn_probability', 0) > 0.5:
            # Create retention campaign
            campaign_type = RetentionCampaignType.WINBACK if trigger_event == "cancellation" else RetentionCampaignType.PAUSE_PREVENTION
            
            campaign = RetentionCampaign(
                customer_id=subscription.customer_id,
                subscription_id=subscription.id,
                campaign_type=campaign_type,
                name=f"Retention Campaign - {trigger_event}",
                trigger_event=trigger_event,
                discount_percentage=20.0,  # 20% discount
                discount_duration_months=3
            )
            
            self.retention_campaigns.append(campaign)
            
            self.logger.info(f"Triggered retention campaign for subscription {subscription.id}")
    
    def _calculate_revenue_retention_rate(self) -> float:
        """Calculate monthly revenue retention rate"""
        
        # Simplified calculation - would be more complex in production
        month_ago = datetime.now() - timedelta(days=30)
        
        # Revenue from subscriptions that were active a month ago
        baseline_revenue = 0.0
        retained_revenue = 0.0
        
        for subscription in self.subscriptions.values():
            if subscription.started_at <= month_ago:
                plan = self.plans.get(subscription.plan_id)
                if plan:
                    monthly_revenue = plan.monthly_equivalent_price
                    baseline_revenue += monthly_revenue
                    
                    # If still active, count as retained
                    if subscription.status == SubscriptionStatus.ACTIVE:
                        retained_revenue += monthly_revenue
        
        return (retained_revenue / baseline_revenue * 100) if baseline_revenue > 0 else 0
    
    def _get_plan_performance_analytics(self) -> Dict[str, Any]:
        """Get performance analytics for each plan"""
        
        plan_analytics = {}
        
        for plan_id, plan in self.plans.items():
            subscriptions = [s for s in self.subscriptions.values() if s.plan_id == plan_id]
            active_subs = [s for s in subscriptions if s.status == SubscriptionStatus.ACTIVE]
            trial_subs = [s for s in subscriptions if s.status == SubscriptionStatus.TRIALING]
            canceled_subs = [s for s in subscriptions if s.status == SubscriptionStatus.CANCELED]
            
            # Calculate metrics
            mrr = len(active_subs) * plan.monthly_equivalent_price
            churn_count = len([s for s in canceled_subs if s.canceled_at and 
                             (datetime.now() - s.canceled_at).days <= 30])
            
            plan_analytics[plan.name] = {
                'plan_id': plan_id,
                'active_subscriptions': len(active_subs),
                'trial_subscriptions': len(trial_subs),
                'canceled_subscriptions': len(canceled_subs),
                'monthly_recurring_revenue': mrr,
                'monthly_churn_count': churn_count,
                'average_lifetime_value': statistics.mean([s.total_paid for s in canceled_subs]) if canceled_subs else 0
            }
        
        return plan_analytics
    
    def _calculate_payment_success_rate(self) -> float:
        """Calculate overall payment success rate"""
        
        if not self.invoices:
            return 0.0
        
        paid_invoices = len([inv for inv in self.invoices if inv.status == PaymentStatus.PAID])
        return (paid_invoices / len(self.invoices)) * 100
    
    def _calculate_dunning_recovery_rate(self) -> float:
        """Calculate dunning campaign recovery rate"""
        
        completed_campaigns = [c for c in self.dunning_campaigns if c.completed_at]
        if not completed_campaigns:
            return 0.0
        
        successful_recoveries = len([c for c in completed_campaigns if c.was_successful])
        return (successful_recoveries / len(completed_campaigns)) * 100