"""
Affiliate Marketing System - Comprehensive affiliate tracking and management.

This module implements a complete affiliate marketing system with tracking,
commission calculation, automated payments, performance analytics, and
fraud detection for revenue optimization through partner marketing.
"""

import asyncio
import logging
import hashlib
import urllib.parse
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


class AffiliateStatus(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended" 
    TERMINATED = "terminated"
    PAUSED = "paused"


class CommissionType(Enum):
    PERCENTAGE = "percentage"
    FIXED = "fixed"
    TIERED = "tiered"
    HYBRID = "hybrid"


class ConversionType(Enum):
    SALE = "sale"
    LEAD = "lead"
    CLICK = "click"
    IMPRESSION = "impression"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"


class PaymentStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PAID = "paid"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DISPUTED = "disputed"


class TrackingMethod(Enum):
    URL_PARAMETER = "url_parameter"
    COOKIE = "cookie"
    PIXEL = "pixel"
    POSTBACK = "postback"
    API = "api"


@dataclass
class Affiliate:
    """Affiliate partner profile"""
    id: str = field(default_factory=lambda: str(uuid4()))
    email: str = ""
    name: str = ""
    company: str = ""
    website: str = ""
    
    # Status and configuration
    status: AffiliateStatus = AffiliateStatus.PENDING
    commission_type: CommissionType = CommissionType.PERCENTAGE
    commission_rate: float = 0.10  # 10% default
    fixed_commission: float = 0.0
    
    # Performance metrics
    total_clicks: int = 0
    total_conversions: int = 0
    total_revenue_generated: float = 0.0
    total_commission_earned: float = 0.0
    conversion_rate: float = 0.0
    average_order_value: float = 0.0
    
    # Tracking
    tracking_id: str = field(default_factory=lambda: str(uuid4())[:8])
    tracking_methods: List[TrackingMethod] = field(default_factory=lambda: [TrackingMethod.URL_PARAMETER])
    
    # Payment details
    payment_method: str = "paypal"
    payment_details: Dict[str, Any] = field(default_factory=dict)
    payment_threshold: float = 50.0  # Minimum payment amount
    payment_frequency: str = "monthly"  # monthly, weekly, bi-weekly
    
    # Restrictions and rules
    allowed_traffic_sources: List[str] = field(default_factory=list)
    prohibited_keywords: List[str] = field(default_factory=list)
    geo_restrictions: List[str] = field(default_factory=list)
    
    # Metadata
    signup_date: datetime = field(default_factory=datetime.now)
    last_activity: Optional[datetime] = None
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    
    @property
    def lifetime_conversion_rate(self) -> float:
        return (self.total_conversions / self.total_clicks * 100) if self.total_clicks > 0 else 0.0
    
    @property
    def earnings_per_click(self) -> float:
        return (self.total_commission_earned / self.total_clicks) if self.total_clicks > 0 else 0.0


@dataclass  
class AffiliateLink:
    """Affiliate tracking link"""
    id: str = field(default_factory=lambda: str(uuid4()))
    affiliate_id: str = ""
    destination_url: str = ""
    tracking_url: str = ""
    
    # Link details
    campaign_name: str = ""
    product_id: Optional[str] = None
    custom_parameters: Dict[str, str] = field(default_factory=dict)
    
    # Performance
    clicks: int = 0
    conversions: int = 0
    revenue: float = 0.0
    
    # Configuration
    is_active: bool = True
    expires_at: Optional[datetime] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    last_clicked: Optional[datetime] = None
    
    @property
    def conversion_rate(self) -> float:
        return (self.conversions / self.clicks * 100) if self.clicks > 0 else 0.0


@dataclass
class Conversion:
    """Affiliate conversion record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    affiliate_id: str = ""
    link_id: str = ""
    
    # Conversion details
    conversion_type: ConversionType = ConversionType.SALE
    order_value: float = 0.0
    commission_amount: float = 0.0
    customer_id: Optional[str] = None
    
    # Tracking
    click_id: Optional[str] = None
    user_agent: str = ""
    ip_address: str = ""
    referrer: str = ""
    
    # Timing
    click_timestamp: Optional[datetime] = None
    conversion_timestamp: datetime = field(default_factory=datetime.now)
    attribution_window_hours: int = 24
    
    # Validation
    is_validated: bool = False
    fraud_score: float = 0.0
    fraud_reasons: List[str] = field(default_factory=list)
    
    # Metadata
    product_id: Optional[str] = None
    campaign_name: str = ""
    custom_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Commission:
    """Commission calculation record"""
    id: str = field(default_factory=lambda: str(uuid4()))
    affiliate_id: str = ""
    conversion_id: str = ""
    
    # Commission details
    base_amount: float = 0.0
    commission_rate: float = 0.0
    commission_amount: float = 0.0
    commission_type: CommissionType = CommissionType.PERCENTAGE
    
    # Status
    status: PaymentStatus = PaymentStatus.PENDING
    payment_batch_id: Optional[str] = None
    
    # Timing
    earned_at: datetime = field(default_factory=datetime.now)
    paid_at: Optional[datetime] = None
    
    # Validation
    is_clawback: bool = False
    clawback_reason: str = ""


class FraudDetector:
    """Fraud detection for affiliate conversions"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.FraudDetector")
        
        # Fraud detection thresholds
        self.max_conversions_per_ip_per_hour = 5
        self.max_conversions_per_affiliate_per_hour = 20
        self.min_click_to_conversion_seconds = 5  # Minimum time for human interaction
        self.max_click_to_conversion_hours = 72   # Maximum attribution window
    
    def analyze_conversion(self, 
                         conversion: Conversion,
                         recent_conversions: List[Conversion],
                         affiliate: Affiliate) -> Dict[str, Any]:
        """Analyze conversion for fraud indicators"""
        
        fraud_score = 0.0
        fraud_reasons = []
        
        # Check conversion timing
        if conversion.click_timestamp:
            time_diff = (conversion.conversion_timestamp - conversion.click_timestamp).total_seconds()
            
            if time_diff < self.min_click_to_conversion_seconds:
                fraud_score += 30
                fraud_reasons.append("Conversion too quick after click")
            
            if time_diff > (self.max_click_to_conversion_hours * 3600):
                fraud_score += 20
                fraud_reasons.append("Conversion outside attribution window")
        
        # Check IP-based patterns
        if conversion.ip_address:
            same_ip_conversions = [
                c for c in recent_conversions 
                if c.ip_address == conversion.ip_address
                and (conversion.conversion_timestamp - c.conversion_timestamp).total_seconds() < 3600
            ]
            
            if len(same_ip_conversions) > self.max_conversions_per_ip_per_hour:
                fraud_score += 40
                fraud_reasons.append("Too many conversions from same IP")
        
        # Check affiliate patterns
        same_affiliate_conversions = [
            c for c in recent_conversions 
            if c.affiliate_id == conversion.affiliate_id
            and (conversion.conversion_timestamp - c.conversion_timestamp).total_seconds() < 3600
        ]
        
        if len(same_affiliate_conversions) > self.max_conversions_per_affiliate_per_hour:
            fraud_score += 25
            fraud_reasons.append("High conversion volume from affiliate")
        
        # Check for unusual user agent patterns
        if not conversion.user_agent or len(conversion.user_agent) < 10:
            fraud_score += 15
            fraud_reasons.append("Missing or suspicious user agent")
        
        # Check for self-referrals (affiliate website in referrer)
        if conversion.referrer and affiliate.website:
            if affiliate.website.lower() in conversion.referrer.lower():
                fraud_score += 10
                fraud_reasons.append("Potential self-referral")
        
        # Normalize fraud score to 0-100
        fraud_score = min(100, fraud_score)
        
        # Determine risk level
        if fraud_score >= 70:
            risk_level = "high"
            recommendation = "Block conversion and investigate affiliate"
        elif fraud_score >= 40:
            risk_level = "medium"
            recommendation = "Hold payment pending manual review"
        elif fraud_score >= 20:
            risk_level = "low"
            recommendation = "Flag for monitoring"
        else:
            risk_level = "minimal"
            recommendation = "Approve conversion"
        
        return {
            'fraud_score': fraud_score,
            'risk_level': risk_level,
            'fraud_reasons': fraud_reasons,
            'recommendation': recommendation
        }


class CommissionCalculator:
    """Commission calculation engine"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.CommissionCalculator")
    
    def calculate_commission(self, 
                           affiliate: Affiliate, 
                           order_value: float,
                           product_id: Optional[str] = None) -> float:
        """Calculate commission amount based on affiliate settings"""
        
        if affiliate.commission_type == CommissionType.PERCENTAGE:
            return order_value * (affiliate.commission_rate / 100)
        
        elif affiliate.commission_type == CommissionType.FIXED:
            return affiliate.fixed_commission
        
        elif affiliate.commission_type == CommissionType.TIERED:
            # Tiered commission based on performance
            total_revenue = affiliate.total_revenue_generated
            
            if total_revenue >= 50000:  # Top tier
                rate = 0.15  # 15%
            elif total_revenue >= 20000:  # Mid tier
                rate = 0.12  # 12%
            elif total_revenue >= 5000:   # Entry tier
                rate = 0.10  # 10%
            else:
                rate = 0.08  # 8% for new affiliates
            
            return order_value * rate
        
        elif affiliate.commission_type == CommissionType.HYBRID:
            # Fixed amount plus percentage
            percentage_commission = order_value * (affiliate.commission_rate / 100)
            return affiliate.fixed_commission + percentage_commission
        
        return 0.0


class AffiliateSystem:
    """
    Comprehensive Affiliate Marketing System
    
    Manages affiliate partnerships, tracking, commission calculation,
    payment processing, and performance analytics for revenue generation.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Core components
        self.fraud_detector = FraudDetector()
        self.commission_calculator = CommissionCalculator()
        
        # Data storage
        self.affiliates: Dict[str, Affiliate] = {}
        self.affiliate_links: Dict[str, AffiliateLink] = {}
        self.conversions: List[Conversion] = []
        self.commissions: List[Commission] = []
        
        # Configuration
        self.base_tracking_url = self.config.get('base_tracking_url', 'https://track.example.com')
        self.default_attribution_window = self.config.get('default_attribution_window_hours', 24)
        self.cookie_duration_days = self.config.get('cookie_duration_days', 30)
        
        self.logger.info("Affiliate System initialized")
    
    def create_affiliate(self,
                        email: str,
                        name: str,
                        company: str = "",
                        website: str = "",
                        commission_type: CommissionType = CommissionType.PERCENTAGE,
                        commission_rate: float = 10.0) -> str:
        """Create a new affiliate partner"""
        
        # Check if affiliate already exists
        existing = next((a for a in self.affiliates.values() if a.email == email), None)
        if existing:
            return existing.id
        
        affiliate = Affiliate(
            email=email,
            name=name,
            company=company,
            website=website,
            commission_type=commission_type,
            commission_rate=commission_rate,
            status=AffiliateStatus.PENDING
        )
        
        self.affiliates[affiliate.id] = affiliate
        
        self.logger.info(f"Created affiliate: {name} ({email})")
        return affiliate.id
    
    def approve_affiliate(self, affiliate_id: str) -> bool:
        """Approve a pending affiliate"""
        
        affiliate = self.affiliates.get(affiliate_id)
        if not affiliate:
            raise ValidationError(f"Affiliate {affiliate_id} not found")
        
        if affiliate.status != AffiliateStatus.PENDING:
            raise ValidationError(f"Affiliate status is {affiliate.status.value}, not pending")
        
        affiliate.status = AffiliateStatus.ACTIVE
        
        self.logger.info(f"Approved affiliate: {affiliate.name}")
        return True
    
    def create_tracking_link(self,
                           affiliate_id: str,
                           destination_url: str,
                           campaign_name: str = "",
                           product_id: Optional[str] = None,
                           custom_parameters: Dict[str, str] = None) -> str:
        """Create a tracking link for an affiliate"""
        
        affiliate = self.affiliates.get(affiliate_id)
        if not affiliate:
            raise ValidationError(f"Affiliate {affiliate_id} not found")
        
        if affiliate.status != AffiliateStatus.ACTIVE:
            raise ValidationError(f"Affiliate is not active (status: {affiliate.status.value})")
        
        # Create affiliate link
        link = AffiliateLink(
            affiliate_id=affiliate_id,
            destination_url=destination_url,
            campaign_name=campaign_name,
            product_id=product_id,
            custom_parameters=custom_parameters or {}
        )
        
        # Generate tracking URL
        tracking_params = {
            'aff_id': affiliate.tracking_id,
            'link_id': link.id[:8],
            'dest': urllib.parse.quote(destination_url)
        }
        
        if campaign_name:
            tracking_params['campaign'] = campaign_name
        
        if product_id:
            tracking_params['product'] = product_id
        
        # Add custom parameters
        if custom_parameters:
            tracking_params.update(custom_parameters)
        
        # Build tracking URL
        query_string = urllib.parse.urlencode(tracking_params)
        link.tracking_url = f"{self.base_tracking_url}/click?{query_string}"
        
        self.affiliate_links[link.id] = link
        
        self.logger.info(f"Created tracking link for affiliate {affiliate.name}: {link.tracking_url}")
        return link.id
    
    def track_click(self, 
                   tracking_id: str,
                   user_agent: str = "",
                   ip_address: str = "",
                   referrer: str = "") -> Optional[str]:
        """Track a click on an affiliate link"""
        
        # Find affiliate by tracking ID
        affiliate = next((a for a in self.affiliates.values() if a.tracking_id == tracking_id), None)
        if not affiliate:
            self.logger.warning(f"Unknown tracking ID: {tracking_id}")
            return None
        
        # Find the link (simplified - in real implementation would parse full URL)
        link = next((l for l in self.affiliate_links.values() if l.affiliate_id == affiliate.id), None)
        if not link:
            self.logger.warning(f"No link found for affiliate {affiliate.id}")
            return None
        
        # Update click metrics
        affiliate.total_clicks += 1
        affiliate.last_activity = datetime.now()
        link.clicks += 1
        link.last_clicked = datetime.now()
        
        # Generate click ID for tracking
        click_id = str(uuid4())
        
        self.logger.info(f"Tracked click for affiliate {affiliate.name}: {click_id}")
        return click_id
    
    def record_conversion(self,
                         tracking_id: str,
                         order_value: float,
                         conversion_type: ConversionType = ConversionType.SALE,
                         customer_id: Optional[str] = None,
                         product_id: Optional[str] = None,
                         click_id: Optional[str] = None,
                         user_agent: str = "",
                         ip_address: str = "",
                         referrer: str = "") -> str:
        """Record an affiliate conversion"""
        
        # Find affiliate
        affiliate = self.affiliates.get(tracking_id)
        if not affiliate:
            # Try finding by tracking_id
            affiliate = next((a for a in self.affiliates.values() if a.tracking_id == tracking_id), None)
        
        if not affiliate:
            raise ValidationError(f"Affiliate not found for tracking ID: {tracking_id}")
        
        if affiliate.status != AffiliateStatus.ACTIVE:
            raise ValidationError(f"Affiliate is not active (status: {affiliate.status.value})")
        
        # Find associated link
        link = next((l for l in self.affiliate_links.values() if l.affiliate_id == affiliate.id), None)
        
        # Create conversion record
        conversion = Conversion(
            affiliate_id=affiliate.id,
            link_id=link.id if link else "",
            conversion_type=conversion_type,
            order_value=order_value,
            customer_id=customer_id,
            click_id=click_id,
            user_agent=user_agent,
            ip_address=ip_address,
            referrer=referrer,
            product_id=product_id
        )
        
        # Fraud detection
        recent_conversions = [
            c for c in self.conversions 
            if (datetime.now() - c.conversion_timestamp).days < 1
        ]
        
        fraud_analysis = self.fraud_detector.analyze_conversion(conversion, recent_conversions, affiliate)
        conversion.fraud_score = fraud_analysis['fraud_score']
        conversion.fraud_reasons = fraud_analysis['fraud_reasons']
        
        # Calculate commission
        commission_amount = self.commission_calculator.calculate_commission(affiliate, order_value, product_id)
        conversion.commission_amount = commission_amount
        
        # Validate conversion based on fraud score
        if fraud_analysis['fraud_score'] < 40:
            conversion.is_validated = True
        else:
            conversion.is_validated = False
            self.logger.warning(f"Conversion flagged for fraud review: {conversion.id}")
        
        # Update affiliate metrics
        if conversion.is_validated:
            affiliate.total_conversions += 1
            affiliate.total_revenue_generated += order_value
            affiliate.total_commission_earned += commission_amount
            affiliate.conversion_rate = affiliate.lifetime_conversion_rate
            
            if affiliate.total_conversions > 0:
                affiliate.average_order_value = affiliate.total_revenue_generated / affiliate.total_conversions
            
            # Update link metrics
            if link:
                link.conversions += 1
                link.revenue += order_value
        
        # Create commission record
        commission = Commission(
            affiliate_id=affiliate.id,
            conversion_id=conversion.id,
            base_amount=order_value,
            commission_rate=affiliate.commission_rate,
            commission_amount=commission_amount,
            commission_type=affiliate.commission_type,
            status=PaymentStatus.PENDING if conversion.is_validated else PaymentStatus.FAILED
        )
        
        # Store records
        self.conversions.append(conversion)
        self.commissions.append(commission)
        
        self.logger.info(f"Recorded conversion for affiliate {affiliate.name}: ${order_value:.2f} (commission: ${commission_amount:.2f})")
        return conversion.id
    
    def get_affiliate_performance(self, 
                                affiliate_id: str,
                                start_date: Optional[datetime] = None,
                                end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get comprehensive affiliate performance metrics"""
        
        affiliate = self.affiliates.get(affiliate_id)
        if not affiliate:
            raise ValidationError(f"Affiliate {affiliate_id} not found")
        
        # Set date range
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        # Filter conversions for date range
        period_conversions = [
            c for c in self.conversions
            if c.affiliate_id == affiliate_id
            and start_date <= c.conversion_timestamp <= end_date
            and c.is_validated
        ]
        
        # Filter commissions for date range
        period_commissions = [
            c for c in self.commissions
            if c.affiliate_id == affiliate_id
            and start_date <= c.earned_at <= end_date
            and c.status != PaymentStatus.FAILED
        ]
        
        # Calculate performance metrics
        period_revenue = sum(c.order_value for c in period_conversions)
        period_commission = sum(c.commission_amount for c in period_commissions)
        period_conversions_count = len(period_conversions)
        
        # Get affiliate links performance
        affiliate_links = [l for l in self.affiliate_links.values() if l.affiliate_id == affiliate_id]
        total_clicks = sum(l.clicks for l in affiliate_links)
        
        performance = {
            'affiliate_id': affiliate_id,
            'affiliate_name': affiliate.name,
            'status': affiliate.status.value,
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'days': (end_date - start_date).days
            },
            'metrics': {
                'clicks': total_clicks,
                'conversions': period_conversions_count,
                'conversion_rate': (period_conversions_count / total_clicks * 100) if total_clicks > 0 else 0,
                'revenue_generated': period_revenue,
                'commission_earned': period_commission,
                'average_order_value': period_revenue / period_conversions_count if period_conversions_count > 0 else 0,
                'earnings_per_click': period_commission / total_clicks if total_clicks > 0 else 0
            },
            'lifetime_metrics': {
                'total_clicks': affiliate.total_clicks,
                'total_conversions': affiliate.total_conversions,
                'total_revenue': affiliate.total_revenue_generated,
                'total_commission': affiliate.total_commission_earned,
                'lifetime_conversion_rate': affiliate.lifetime_conversion_rate,
                'lifetime_aov': affiliate.average_order_value
            },
            'top_products': self._get_top_products_for_affiliate(affiliate_id, period_conversions),
            'payment_info': {
                'pending_commission': sum(
                    c.commission_amount for c in period_commissions 
                    if c.status == PaymentStatus.PENDING
                ),
                'payment_threshold': affiliate.payment_threshold,
                'payment_method': affiliate.payment_method
            }
        }
        
        return performance
    
    def generate_affiliate_payout_report(self, 
                                       payout_date: datetime = None) -> Dict[str, Any]:
        """Generate affiliate payout report for payment processing"""
        
        if not payout_date:
            payout_date = datetime.now()
        
        # Find all pending commissions
        pending_commissions = [
            c for c in self.commissions 
            if c.status == PaymentStatus.PENDING
        ]
        
        # Group by affiliate
        affiliate_payouts = defaultdict(list)
        for commission in pending_commissions:
            affiliate_payouts[commission.affiliate_id].append(commission)
        
        payout_report = {
            'payout_date': payout_date.isoformat(),
            'total_affiliates': len(affiliate_payouts),
            'total_amount': sum(c.commission_amount for c in pending_commissions),
            'payouts': []
        }
        
        for affiliate_id, commissions in affiliate_payouts.items():
            affiliate = self.affiliates.get(affiliate_id)
            if not affiliate:
                continue
            
            total_amount = sum(c.commission_amount for c in commissions)
            
            # Check if affiliate meets payment threshold
            if total_amount >= affiliate.payment_threshold:
                payout = {
                    'affiliate_id': affiliate_id,
                    'affiliate_name': affiliate.name,
                    'affiliate_email': affiliate.email,
                    'payment_method': affiliate.payment_method,
                    'payment_details': affiliate.payment_details,
                    'commission_count': len(commissions),
                    'total_amount': total_amount,
                    'commission_ids': [c.id for c in commissions],
                    'ready_for_payment': True
                }
            else:
                payout = {
                    'affiliate_id': affiliate_id,
                    'affiliate_name': affiliate.name,
                    'total_amount': total_amount,
                    'payment_threshold': affiliate.payment_threshold,
                    'ready_for_payment': False,
                    'reason': f"Below payment threshold of ${affiliate.payment_threshold:.2f}"
                }
            
            payout_report['payouts'].append(payout)
        
        # Sort by amount descending
        payout_report['payouts'].sort(key=lambda x: x.get('total_amount', 0), reverse=True)
        
        # Calculate summary
        ready_payouts = [p for p in payout_report['payouts'] if p.get('ready_for_payment', False)]
        payout_report['summary'] = {
            'ready_for_payment': len(ready_payouts),
            'ready_amount': sum(p['total_amount'] for p in ready_payouts),
            'below_threshold': len(payout_report['payouts']) - len(ready_payouts)
        }
        
        return payout_report
    
    def process_affiliate_payments(self, payout_batch_id: str, affiliate_ids: List[str]) -> Dict[str, Any]:
        """Process payments for specified affiliates"""
        
        payment_results = {
            'batch_id': payout_batch_id,
            'processed_at': datetime.now().isoformat(),
            'results': [],
            'summary': {
                'successful': 0,
                'failed': 0,
                'total_amount': 0.0
            }
        }
        
        for affiliate_id in affiliate_ids:
            affiliate = self.affiliates.get(affiliate_id)
            if not affiliate:
                continue
            
            # Find pending commissions
            pending_commissions = [
                c for c in self.commissions 
                if c.affiliate_id == affiliate_id and c.status == PaymentStatus.PENDING
            ]
            
            if not pending_commissions:
                continue
            
            total_amount = sum(c.commission_amount for c in pending_commissions)
            
            # Simulate payment processing (in real implementation, would call payment API)
            payment_successful = True  # Would be determined by actual payment processor
            
            if payment_successful:
                # Update commission records
                for commission in pending_commissions:
                    commission.status = PaymentStatus.PAID
                    commission.payment_batch_id = payout_batch_id
                    commission.paid_at = datetime.now()
                
                payment_results['results'].append({
                    'affiliate_id': affiliate_id,
                    'affiliate_name': affiliate.name,
                    'amount': total_amount,
                    'status': 'success',
                    'commission_count': len(pending_commissions)
                })
                
                payment_results['summary']['successful'] += 1
                payment_results['summary']['total_amount'] += total_amount
                
            else:
                # Mark as failed
                for commission in pending_commissions:
                    commission.status = PaymentStatus.FAILED
                
                payment_results['results'].append({
                    'affiliate_id': affiliate_id,
                    'affiliate_name': affiliate.name,
                    'amount': total_amount,
                    'status': 'failed',
                    'error': 'Payment processing failed'
                })
                
                payment_results['summary']['failed'] += 1
        
        return payment_results
    
    def get_system_analytics(self, 
                           start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get comprehensive affiliate system analytics"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()
        
        # Filter data for period
        period_conversions = [
            c for c in self.conversions
            if start_date <= c.conversion_timestamp <= end_date
            and c.is_validated
        ]
        
        period_commissions = [
            c for c in self.commissions
            if start_date <= c.earned_at <= end_date
            and c.status != PaymentStatus.FAILED
        ]
        
        # Calculate system metrics
        total_revenue = sum(c.order_value for c in period_conversions)
        total_commissions = sum(c.commission_amount for c in period_commissions)
        
        # Active affiliates
        active_affiliates = [a for a in self.affiliates.values() if a.status == AffiliateStatus.ACTIVE]
        
        # Top performers
        affiliate_performance = {}
        for affiliate in active_affiliates:
            affiliate_conversions = [c for c in period_conversions if c.affiliate_id == affiliate.id]
            affiliate_revenue = sum(c.order_value for c in affiliate_conversions)
            affiliate_performance[affiliate.id] = {
                'name': affiliate.name,
                'revenue': affiliate_revenue,
                'conversions': len(affiliate_conversions)
            }
        
        # Sort by revenue
        top_performers = sorted(
            affiliate_performance.values(),
            key=lambda x: x['revenue'],
            reverse=True
        )[:10]
        
        analytics = {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'days': (end_date - start_date).days
            },
            'overview': {
                'total_affiliates': len(self.affiliates),
                'active_affiliates': len(active_affiliates),
                'total_conversions': len(period_conversions),
                'total_revenue': total_revenue,
                'total_commissions': total_commissions,
                'commission_rate': (total_commissions / total_revenue * 100) if total_revenue > 0 else 0,
                'average_order_value': total_revenue / len(period_conversions) if period_conversions else 0
            },
            'top_performers': top_performers,
            'fraud_metrics': {
                'total_conversions_analyzed': len([c for c in period_conversions if c.fraud_score > 0]),
                'high_risk_conversions': len([c for c in period_conversions if c.fraud_score >= 70]),
                'blocked_conversions': len([c for c in self.conversions if not c.is_validated]),
                'average_fraud_score': statistics.mean([c.fraud_score for c in period_conversions if c.fraud_score > 0]) if period_conversions else 0
            },
            'payment_metrics': {
                'pending_payments': sum(c.commission_amount for c in self.commissions if c.status == PaymentStatus.PENDING),
                'paid_commissions': sum(c.commission_amount for c in period_commissions if c.status == PaymentStatus.PAID),
                'failed_payments': sum(c.commission_amount for c in period_commissions if c.status == PaymentStatus.FAILED)
            }
        }
        
        return analytics
    
    def _get_top_products_for_affiliate(self, 
                                      affiliate_id: str, 
                                      conversions: List[Conversion]) -> List[Dict[str, Any]]:
        """Get top performing products for an affiliate"""
        
        product_performance = defaultdict(lambda: {'conversions': 0, 'revenue': 0.0})
        
        for conversion in conversions:
            if conversion.product_id:
                product_performance[conversion.product_id]['conversions'] += 1
                product_performance[conversion.product_id]['revenue'] += conversion.order_value
        
        # Sort by revenue
        top_products = []
        for product_id, metrics in product_performance.items():
            top_products.append({
                'product_id': product_id,
                'conversions': metrics['conversions'],
                'revenue': metrics['revenue']
            })
        
        top_products.sort(key=lambda x: x['revenue'], reverse=True)
        return top_products[:10]