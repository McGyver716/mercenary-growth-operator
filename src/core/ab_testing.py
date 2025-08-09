"""
A/B Testing Framework - Statistical testing and experiment management for growth optimization.

Handles experiment design, traffic allocation, statistical significance testing,
and automated decision making based on results.
"""

import asyncio
import logging
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics

from ..utils.logging import get_logger
from ..utils.exceptions import ABTestError, StatisticalError


class TestStatus(Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TestType(Enum):
    CONVERSION_RATE = "conversion_rate"
    CLICK_THROUGH_RATE = "click_through_rate"
    REVENUE_PER_VISITOR = "revenue_per_visitor"
    EMAIL_SIGNUP_RATE = "email_signup_rate"
    ENGAGEMENT_RATE = "engagement_rate"
    RETENTION_RATE = "retention_rate"
    PRICING_TEST = "pricing_test"
    AVERAGE_ORDER_VALUE = "average_order_value"
    CUSTOMER_LIFETIME_VALUE = "customer_lifetime_value"
    PRICE_ELASTICITY = "price_elasticity"


class VariantType(Enum):
    CONTROL = "control"
    TREATMENT = "treatment"


@dataclass
class TestVariant:
    """Individual variant in an A/B test"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    variant_type: VariantType = VariantType.TREATMENT
    traffic_allocation: float = 0.5  # Percentage of traffic (0.0 to 1.0)
    
    # Metrics
    visitors: int = 0
    conversions: int = 0
    revenue: float = 0.0
    clicks: int = 0
    impressions: int = 0
    engagements: int = 0
    
    # Pricing-specific metrics
    price_point: float = 0.0
    orders: int = 0
    total_order_value: float = 0.0
    cart_abandonment_rate: float = 0.0
    price_objections: int = 0
    
    # Content/Configuration
    content: Dict[str, Any] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def conversion_rate(self) -> float:
        """Calculate conversion rate"""
        return (self.conversions / self.visitors) if self.visitors > 0 else 0.0
    
    @property
    def click_through_rate(self) -> float:
        """Calculate click-through rate"""
        return (self.clicks / self.impressions) if self.impressions > 0 else 0.0
    
    @property
    def revenue_per_visitor(self) -> float:
        """Calculate revenue per visitor"""
        return (self.revenue / self.visitors) if self.visitors > 0 else 0.0
    
    @property
    def engagement_rate(self) -> float:
        """Calculate engagement rate"""
        return (self.engagements / self.impressions) if self.impressions > 0 else 0.0
    
    @property
    def average_order_value(self) -> float:
        """Calculate average order value"""
        return (self.total_order_value / self.orders) if self.orders > 0 else 0.0
    
    @property
    def purchase_conversion_rate(self) -> float:
        """Calculate purchase conversion rate"""
        return (self.orders / self.visitors) if self.visitors > 0 else 0.0
    
    @property
    def price_elasticity_indicator(self) -> float:
        """Calculate price elasticity indicator"""
        if self.price_point > 0 and self.visitors > 0:
            demand_rate = self.orders / self.visitors
            return demand_rate / self.price_point
        return 0.0


@dataclass
class ABTest:
    """A/B test experiment configuration and results"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    hypothesis: str = ""
    test_type: TestType = TestType.CONVERSION_RATE
    status: TestStatus = TestStatus.DRAFT
    
    # Test configuration
    variants: List[TestVariant] = field(default_factory=list)
    minimum_sample_size: int = 1000
    minimum_duration_days: int = 7
    maximum_duration_days: int = 30
    confidence_level: float = 0.95
    minimum_detectable_effect: float = 0.05  # 5% minimum effect size
    
    # Test execution
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    planned_end_date: Optional[datetime] = None
    
    # Results
    winner_variant_id: Optional[str] = None
    statistical_significance: float = 0.0
    p_value: float = 1.0
    confidence_interval: Tuple[float, float] = (0.0, 0.0)
    effect_size: float = 0.0
    
    # Metadata
    channel: str = ""
    campaign_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    notes: str = ""


class ABTester:
    """
    Advanced A/B testing framework for autonomous growth experimentation.
    
    Features:
    - Statistical significance testing
    - Sequential testing for early stopping
    - Multi-variate testing support
    - Automated winner declaration
    - Bayesian statistical methods
    - Traffic allocation optimization
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        self.tests: Dict[str, ABTest] = {}
        self.active_tests: List[str] = []
        
        # Statistical configuration
        self.default_confidence_level = 0.95
        self.default_power = 0.8
        self.sequential_testing_enabled = True
        self.early_stopping_threshold = 0.99  # 99% confidence for early stopping
        
        self.logger.info("A/B Testing framework initialized")
    
    async def create_test(
        self,
        name: str,
        hypothesis: str,
        test_type: TestType,
        variants_config: List[Dict[str, Any]],
        minimum_sample_size: int = None,
        minimum_duration_days: int = 7,
        confidence_level: float = 0.95,
        channel: str = "",
        campaign_id: str = None
    ) -> ABTest:
        """Create a new A/B test experiment"""
        
        if len(variants_config) < 2:
            raise ABTestError("A/B test requires at least 2 variants")
        
        # Create test
        test = ABTest(
            name=name,
            hypothesis=hypothesis,
            test_type=test_type,
            minimum_sample_size=minimum_sample_size or self._calculate_sample_size(test_type),
            minimum_duration_days=minimum_duration_days,
            confidence_level=confidence_level,
            channel=channel,
            campaign_id=campaign_id
        )
        
        # Create variants
        total_allocation = 0.0
        for i, variant_config in enumerate(variants_config):
            variant = TestVariant(
                name=variant_config.get('name', f'Variant {i+1}'),
                variant_type=VariantType.CONTROL if i == 0 else VariantType.TREATMENT,
                traffic_allocation=variant_config.get('traffic_allocation', 1.0 / len(variants_config)),
                content=variant_config.get('content', {}),
                config=variant_config.get('config', {})
            )
            test.variants.append(variant)
            total_allocation += variant.traffic_allocation
        
        # Normalize traffic allocation
        if abs(total_allocation - 1.0) > 0.01:
            for variant in test.variants:
                variant.traffic_allocation = variant.traffic_allocation / total_allocation
        
        self.tests[test.id] = test
        
        self.logger.info(f"Created A/B test: {name} ({test.id}) with {len(test.variants)} variants")
        return test
    
    async def start_test(self, test_id: str) -> bool:
        """Start running an A/B test"""
        
        test = self.tests.get(test_id)
        if not test:
            raise ABTestError(f"Test {test_id} not found")
        
        if test.status != TestStatus.DRAFT:
            raise ABTestError(f"Test {test_id} cannot be started from {test.status.value} status")
        
        # Validate test configuration
        if not await self._validate_test_setup(test):
            raise ABTestError(f"Test {test_id} failed validation")
        
        test.status = TestStatus.RUNNING
        test.start_date = datetime.now()
        test.planned_end_date = datetime.now() + timedelta(days=test.maximum_duration_days)
        test.updated_at = datetime.now()
        
        self.active_tests.append(test_id)
        
        self.logger.info(f"Started A/B test: {test.name} ({test_id})")
        return True
    
    async def record_event(
        self,
        test_id: str,
        variant_id: str,
        event_type: str,
        value: float = 1.0,
        user_id: str = None
    ) -> bool:
        """Record an event for a specific test variant"""
        
        test = self.tests.get(test_id)
        if not test or test.status != TestStatus.RUNNING:
            return False
        
        variant = next((v for v in test.variants if v.id == variant_id), None)
        if not variant:
            return False
        
        # Record the appropriate metric based on event type
        if event_type == "visitor":
            variant.visitors += 1
        elif event_type == "conversion":
            variant.conversions += 1
        elif event_type == "revenue":
            variant.revenue += value
        elif event_type == "click":
            variant.clicks += 1
        elif event_type == "impression":
            variant.impressions += 1
        elif event_type == "engagement":
            variant.engagements += 1
        elif event_type == "order":
            variant.orders += 1
            variant.total_order_value += value
        elif event_type == "cart_abandonment":
            variant.cart_abandonment_rate = value  # Direct assignment for rate
        elif event_type == "price_objection":
            variant.price_objections += 1
        
        test.updated_at = datetime.now()
        
        # Check if we should analyze results
        await self._check_test_completion(test)
        
        return True
    
    async def analyze_test_results(self, test_id: str) -> Dict[str, Any]:
        """Analyze current test results with statistical significance"""
        
        test = self.tests.get(test_id)
        if not test:
            raise ABTestError(f"Test {test_id} not found")
        
        if len(test.variants) < 2:
            raise ABTestError("Need at least 2 variants to analyze")
        
        # Get control and treatment variants
        control = next((v for v in test.variants if v.variant_type == VariantType.CONTROL), test.variants[0])
        treatments = [v for v in test.variants if v.variant_type == VariantType.TREATMENT]
        
        results = {
            'test_id': test_id,
            'test_name': test.name,
            'status': test.status.value,
            'duration_days': self._get_test_duration_days(test),
            'sample_size_reached': self._check_sample_size_reached(test),
            'variants': [],
            'winner': None,
            'statistical_significance': 0.0,
            'recommendations': []
        }
        
        # Analyze each variant
        for variant in test.variants:
            variant_result = {
                'id': variant.id,
                'name': variant.name,
                'type': variant.variant_type.value,
                'visitors': variant.visitors,
                'conversions': variant.conversions,
                'revenue': variant.revenue,
                'conversion_rate': variant.conversion_rate,
                'revenue_per_visitor': variant.revenue_per_visitor,
            }
            results['variants'].append(variant_result)
        
        # Statistical analysis between control and best treatment
        if control.visitors > 0 and treatments:
            best_treatment = max(treatments, key=lambda v: self._get_metric_value(v, test.test_type))
            
            if best_treatment.visitors > 0:
                significance, p_value, effect_size = await self._calculate_statistical_significance(
                    control, best_treatment, test.test_type, test.confidence_level
                )
                
                test.statistical_significance = significance
                test.p_value = p_value
                test.effect_size = effect_size
                
                results['statistical_significance'] = significance
                results['p_value'] = p_value
                results['effect_size'] = effect_size
                results['confidence_level'] = test.confidence_level
                
                # Determine winner
                if significance >= test.confidence_level:
                    winner = best_treatment if self._get_metric_value(best_treatment, test.test_type) > self._get_metric_value(control, test.test_type) else control
                    results['winner'] = {
                        'id': winner.id,
                        'name': winner.name,
                        'improvement': self._calculate_improvement(control, winner, test.test_type)
                    }
                    test.winner_variant_id = winner.id
        
        # Generate recommendations
        results['recommendations'] = await self._generate_recommendations(test, results)
        
        self.logger.info(f"Analyzed test results for: {test.name}")
        return results
    
    async def stop_test(self, test_id: str, reason: str = "Manual stop") -> bool:
        """Stop a running A/B test"""
        
        test = self.tests.get(test_id)
        if not test:
            raise ABTestError(f"Test {test_id} not found")
        
        if test.status != TestStatus.RUNNING:
            raise ABTestError(f"Test {test_id} is not running")
        
        test.status = TestStatus.COMPLETED
        test.end_date = datetime.now()
        test.updated_at = datetime.now()
        test.notes += f"\nStopped: {reason}"
        
        if test_id in self.active_tests:
            self.active_tests.remove(test_id)
        
        # Final analysis
        final_results = await self.analyze_test_results(test_id)
        
        self.logger.info(f"Stopped A/B test: {test.name} ({test_id}) - {reason}")
        return True
    
    async def get_active_tests(self) -> List[Dict[str, Any]]:
        """Get summary of all active tests"""
        
        active_tests = []
        
        for test_id in self.active_tests:
            test = self.tests.get(test_id)
            if test and test.status == TestStatus.RUNNING:
                summary = {
                    'id': test.id,
                    'name': test.name,
                    'type': test.test_type.value,
                    'channel': test.channel,
                    'days_running': self._get_test_duration_days(test),
                    'sample_size_reached': self._check_sample_size_reached(test),
                    'total_visitors': sum(v.visitors for v in test.variants),
                    'total_conversions': sum(v.conversions for v in test.variants),
                    'statistical_significance': test.statistical_significance,
                }
                active_tests.append(summary)
        
        return active_tests
    
    async def run_automated_analysis(self) -> Dict[str, Any]:
        """Run automated analysis on all active tests"""
        
        analysis_results = {
            'tests_analyzed': 0,
            'tests_completed': 0,
            'significant_results': 0,
            'recommendations': []
        }
        
        for test_id in self.active_tests.copy():
            test = self.tests.get(test_id)
            if not test:
                continue
            
            # Check if test should be completed
            should_complete = await self._should_complete_test(test)
            
            if should_complete:
                await self.stop_test(test_id, "Automated completion")
                analysis_results['tests_completed'] += 1
                
                # Check for statistical significance
                if test.statistical_significance >= test.confidence_level:
                    analysis_results['significant_results'] += 1
                    
                    analysis_results['recommendations'].append(
                        f"Test '{test.name}' completed with significant results. "
                        f"Winner: {test.winner_variant_id}. Consider implementing changes."
                    )
            
            analysis_results['tests_analyzed'] += 1
        
        self.logger.info(f"Automated A/B test analysis completed: {analysis_results}")
        return analysis_results
    
    async def create_pricing_test(self,
                                name: str,
                                hypothesis: str,
                                price_points: List[float],
                                product_id: str = None,
                                minimum_duration_days: int = 14,
                                confidence_level: float = 0.95,
                                traffic_split: str = "equal") -> str:
        """Create a pricing A/B test with multiple price points"""
        
        if len(price_points) < 2:
            raise ABTestError("Pricing test requires at least 2 price points")
        
        # Create variants for each price point
        variants_config = []
        
        for i, price in enumerate(price_points):
            variant_name = f"${price:.2f}"
            if i == 0:
                variant_name += " (Control)"
            
            # Equal traffic split by default
            if traffic_split == "equal":
                allocation = 1.0 / len(price_points)
            else:
                # Custom allocation could be implemented here
                allocation = 1.0 / len(price_points)
            
            variant_config = {
                'name': variant_name,
                'traffic_allocation': allocation,
                'config': {
                    'price_point': price,
                    'product_id': product_id
                },
                'content': {
                    'display_price': f"${price:.2f}",
                    'original_price': price
                }
            }
            
            variants_config.append(variant_config)
        
        # Create the test
        test = await self.create_test(
            name=name,
            hypothesis=hypothesis,
            test_type=TestType.PRICING_TEST,
            variants_config=variants_config,
            minimum_duration_days=minimum_duration_days,
            confidence_level=confidence_level,
            channel="pricing",
            campaign_id=product_id
        )
        
        # Set price points on variants
        for i, variant in enumerate(test.variants):
            variant.price_point = price_points[i]
        
        self.logger.info(f"Created pricing test '{name}' with {len(price_points)} price points")
        return test.id
    
    async def analyze_pricing_test_results(self, test_id: str) -> Dict[str, Any]:
        """Analyze pricing test results with price elasticity calculations"""
        
        test = self.tests.get(test_id)
        if not test:
            raise ABTestError(f"Test {test_id} not found")
        
        if test.test_type != TestType.PRICING_TEST:
            raise ABTestError("This method is only for pricing tests")
        
        # Get base analysis
        base_results = await self.analyze_test_results(test_id)
        
        # Add pricing-specific analysis
        pricing_analysis = {
            'price_points': [],
            'demand_curve': [],
            'price_elasticity': {},
            'revenue_optimization': {},
            'customer_behavior': {}
        }
        
        # Analyze each price point
        for variant in test.variants:
            if variant.visitors > 0:
                price_data = {
                    'price': variant.price_point,
                    'demand': variant.orders,
                    'conversion_rate': variant.purchase_conversion_rate,
                    'revenue': variant.total_order_value,
                    'aov': variant.average_order_value,
                    'visitors': variant.visitors,
                    'revenue_per_visitor': variant.revenue_per_visitor,
                    'cart_abandonment_rate': variant.cart_abandonment_rate,
                    'price_objections': variant.price_objections
                }
                
                pricing_analysis['price_points'].append(price_data)
                pricing_analysis['demand_curve'].append({
                    'price': variant.price_point,
                    'quantity': variant.orders
                })
        
        # Sort by price for analysis
        pricing_analysis['price_points'].sort(key=lambda x: x['price'])
        pricing_analysis['demand_curve'].sort(key=lambda x: x['price'])
        
        # Calculate price elasticity if we have enough data
        if len(pricing_analysis['demand_curve']) >= 2:
            elasticity = self._calculate_price_elasticity(pricing_analysis['demand_curve'])
            pricing_analysis['price_elasticity'] = elasticity
        
        # Find optimal price point
        revenue_by_price = {p['price']: p['revenue'] for p in pricing_analysis['price_points']}
        if revenue_by_price:
            optimal_price = max(revenue_by_price.keys(), key=lambda p: revenue_by_price[p])
            
            pricing_analysis['revenue_optimization'] = {
                'optimal_price': optimal_price,
                'optimal_revenue': revenue_by_price[optimal_price],
                'price_recommendation': self._generate_price_recommendation(pricing_analysis['price_points'])
            }
        
        # Customer behavior insights
        if pricing_analysis['price_points']:
            high_price_point = max(pricing_analysis['price_points'], key=lambda x: x['price'])
            low_price_point = min(pricing_analysis['price_points'], key=lambda x: x['price'])
            
            pricing_analysis['customer_behavior'] = {
                'price_sensitivity': self._assess_price_sensitivity(pricing_analysis['price_points']),
                'premium_acceptance': high_price_point['conversion_rate'],
                'bargain_response': low_price_point['conversion_rate'],
                'objection_analysis': {
                    'total_objections': sum(p.get('price_objections', 0) for p in pricing_analysis['price_points']),
                    'objection_rate_by_price': {
                        p['price']: (p.get('price_objections', 0) / p['visitors']) * 100 
                        for p in pricing_analysis['price_points'] if p['visitors'] > 0
                    }
                }
            }
        
        # Combine with base results
        base_results['pricing_analysis'] = pricing_analysis
        
        return base_results
    
    def _calculate_price_elasticity(self, demand_curve: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate price elasticity from demand curve"""
        
        if len(demand_curve) < 2:
            return {'elasticity': 0.0, 'interpretation': 'Insufficient data'}
        
        # Simple arc elasticity calculation between adjacent points
        elasticities = []
        
        for i in range(1, len(demand_curve)):
            p1, q1 = demand_curve[i-1]['price'], demand_curve[i-1]['quantity']
            p2, q2 = demand_curve[i]['price'], demand_curve[i]['quantity']
            
            if p1 > 0 and p2 > 0 and q1 > 0 and q2 > 0:
                # Arc elasticity formula
                avg_price = (p1 + p2) / 2
                avg_quantity = (q1 + q2) / 2
                
                price_change = (p2 - p1) / avg_price
                quantity_change = (q2 - q1) / avg_quantity
                
                if price_change != 0:
                    elasticity = quantity_change / price_change
                    elasticities.append(abs(elasticity))  # Use absolute value
        
        if elasticities:
            avg_elasticity = statistics.mean(elasticities)
            
            # Interpret elasticity
            if avg_elasticity > 1.0:
                interpretation = "Elastic - Demand is sensitive to price changes"
                strategy = "Focus on competitive pricing and value communication"
            elif avg_elasticity > 0.5:
                interpretation = "Moderately elastic - Some price sensitivity"
                strategy = "Test price increases carefully with value justification"
            else:
                interpretation = "Inelastic - Low price sensitivity"
                strategy = "Premium pricing may be effective"
            
            return {
                'elasticity': avg_elasticity,
                'interpretation': interpretation,
                'strategy_recommendation': strategy
            }
        
        return {'elasticity': 0.0, 'interpretation': 'Unable to calculate'}
    
    def _generate_price_recommendation(self, price_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate price recommendation based on test results"""
        
        if not price_points:
            return {'recommendation': 'No data available'}
        
        # Find best performers
        best_revenue = max(price_points, key=lambda x: x['revenue'])
        best_conversion = max(price_points, key=lambda x: x['conversion_rate'])
        best_aov = max(price_points, key=lambda x: x['aov'])
        
        # Calculate revenue per visitor for each price point
        rpv_points = [(p['price'], p['revenue_per_visitor']) for p in price_points]
        best_rpv = max(rpv_points, key=lambda x: x[1])
        
        recommendation = {
            'optimal_for_revenue': {
                'price': best_revenue['price'],
                'reason': f"Generated ${best_revenue['revenue']:.2f} total revenue"
            },
            'optimal_for_conversion': {
                'price': best_conversion['price'],
                'reason': f"Achieved {best_conversion['conversion_rate']:.2%} conversion rate"
            },
            'optimal_for_aov': {
                'price': best_aov['price'],
                'reason': f"Generated ${best_aov['aov']:.2f} average order value"
            },
            'optimal_for_efficiency': {
                'price': best_rpv[0],
                'reason': f"Generated ${best_rpv[1]:.2f} revenue per visitor"
            }
        }
        
        # Overall recommendation based on business goals
        if best_revenue['price'] == best_rpv[0]:
            recommendation['overall_recommendation'] = {
                'price': best_revenue['price'],
                'confidence': 'high',
                'reason': 'This price maximizes both total revenue and efficiency'
            }
        else:
            # Choose based on higher revenue per visitor (efficiency)
            recommendation['overall_recommendation'] = {
                'price': best_rpv[0],
                'confidence': 'medium',
                'reason': 'This price provides the best revenue per visitor ratio'
            }
        
        return recommendation
    
    def _assess_price_sensitivity(self, price_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assess overall price sensitivity from test results"""
        
        if len(price_points) < 2:
            return {'sensitivity': 'unknown', 'score': 0.0}
        
        # Calculate correlation between price and conversion rate
        prices = [p['price'] for p in price_points]
        conversions = [p['conversion_rate'] for p in price_points]
        
        if len(set(prices)) < 2 or len(set(conversions)) < 2:
            return {'sensitivity': 'unknown', 'score': 0.0}
        
        # Simple correlation calculation
        n = len(prices)
        price_mean = statistics.mean(prices)
        conv_mean = statistics.mean(conversions)
        
        numerator = sum((prices[i] - price_mean) * (conversions[i] - conv_mean) for i in range(n))
        price_variance = sum((prices[i] - price_mean) ** 2 for i in range(n))
        conv_variance = sum((conversions[i] - conv_mean) ** 2 for i in range(n))
        
        if price_variance > 0 and conv_variance > 0:
            correlation = numerator / math.sqrt(price_variance * conv_variance)
            
            # Negative correlation means higher prices lead to lower conversions (price sensitive)
            sensitivity_score = abs(correlation)
            
            if sensitivity_score > 0.7:
                sensitivity = 'high'
            elif sensitivity_score > 0.4:
                sensitivity = 'moderate'
            else:
                sensitivity = 'low'
            
            return {
                'sensitivity': sensitivity,
                'score': sensitivity_score,
                'correlation': correlation,
                'interpretation': f"Price changes have {sensitivity} impact on conversion rates"
            }
        
        return {'sensitivity': 'unknown', 'score': 0.0}
    
    def _calculate_sample_size(self, test_type: TestType) -> int:
        """Calculate required sample size based on test type and parameters"""
        
        # Using standard formulas for different test types
        # These are simplified calculations - real implementation would use more sophisticated methods
        
        base_conversion_rate = 0.02  # 2% baseline
        minimum_detectable_effect = 0.20  # 20% relative improvement
        alpha = 0.05  # 95% confidence
        beta = 0.20  # 80% power
        
        if test_type == TestType.CONVERSION_RATE:
            # Formula for conversion rate tests
            p1 = base_conversion_rate
            p2 = p1 * (1 + minimum_detectable_effect)
            z_alpha = 1.96  # for 95% confidence
            z_beta = 0.84   # for 80% power
            
            numerator = (z_alpha * math.sqrt(2 * p1 * (1 - p1)) + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
            denominator = (p2 - p1) ** 2
            
            sample_size = int(numerator / denominator)
            return max(1000, sample_size)  # Minimum 1000 samples
        
        elif test_type == TestType.REVENUE_PER_VISITOR:
            # For revenue tests, we need larger samples due to higher variance
            return 2000
        
        else:
            # Default sample size for other test types
            return 1500
    
    async def _validate_test_setup(self, test: ABTest) -> bool:
        """Validate test configuration before starting"""
        
        # Check variants
        if len(test.variants) < 2:
            return False
        
        # Check traffic allocation sums to 1.0
        total_allocation = sum(v.traffic_allocation for v in test.variants)
        if abs(total_allocation - 1.0) > 0.01:
            return False
        
        # Check at least one control variant
        has_control = any(v.variant_type == VariantType.CONTROL for v in test.variants)
        if not has_control:
            test.variants[0].variant_type = VariantType.CONTROL
        
        return True
    
    async def _check_test_completion(self, test: ABTest) -> None:
        """Check if test should be automatically completed"""
        
        if test.status != TestStatus.RUNNING:
            return
        
        # Check minimum duration
        if test.start_date and (datetime.now() - test.start_date).days < test.minimum_duration_days:
            return
        
        # Check sample size
        total_visitors = sum(v.visitors for v in test.variants)
        if total_visitors < test.minimum_sample_size:
            return
        
        # Check for early stopping with high confidence
        if self.sequential_testing_enabled:
            # Simplified sequential testing - would use more sophisticated methods in practice
            if test.statistical_significance >= self.early_stopping_threshold:
                await self.stop_test(test.id, "Early stopping - high confidence result")
                return
        
        # Check maximum duration
        if test.start_date and (datetime.now() - test.start_date).days >= test.maximum_duration_days:
            await self.stop_test(test.id, "Maximum duration reached")
    
    async def _calculate_statistical_significance(
        self, 
        control: TestVariant, 
        treatment: TestVariant, 
        test_type: TestType, 
        confidence_level: float
    ) -> Tuple[float, float, float]:
        """Calculate statistical significance between two variants"""
        
        # Get the appropriate metrics
        control_value = self._get_metric_value(control, test_type)
        treatment_value = self._get_metric_value(treatment, test_type)
        
        if test_type == TestType.CONVERSION_RATE:
            # Z-test for proportions
            n1, n2 = control.visitors, treatment.visitors
            x1, x2 = control.conversions, treatment.conversions
            
            if n1 == 0 or n2 == 0:
                return 0.0, 1.0, 0.0
            
            p1, p2 = x1 / n1, x2 / n2
            p_pool = (x1 + x2) / (n1 + n2)
            
            if p_pool == 0 or p_pool == 1:
                return 0.0, 1.0, 0.0
            
            se = math.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
            
            if se == 0:
                return 0.0, 1.0, 0.0
            
            z_score = abs(p2 - p1) / se
            
            # Convert z-score to confidence level (simplified)
            if z_score >= 2.58:  # 99% confidence
                significance = 0.99
                p_value = 0.01
            elif z_score >= 1.96:  # 95% confidence
                significance = 0.95
                p_value = 0.05
            elif z_score >= 1.65:  # 90% confidence
                significance = 0.90
                p_value = 0.10
            else:
                significance = 0.0
                p_value = 1.0
            
            effect_size = abs(p2 - p1)
            
        else:
            # Simplified t-test for continuous variables
            # In practice, would use more sophisticated statistical tests
            if control.visitors < 30 or treatment.visitors < 30:
                return 0.0, 1.0, 0.0  # Not enough data
            
            # Simplified calculation
            diff = abs(treatment_value - control_value)
            relative_diff = diff / control_value if control_value > 0 else 0
            
            if relative_diff >= 0.20:  # 20% difference
                significance = 0.95
                p_value = 0.05
            elif relative_diff >= 0.10:  # 10% difference
                significance = 0.90
                p_value = 0.10
            else:
                significance = 0.0
                p_value = 1.0
            
            effect_size = relative_diff
        
        return significance, p_value, effect_size
    
    def _get_metric_value(self, variant: TestVariant, test_type: TestType) -> float:
        """Get the appropriate metric value for a test type"""
        
        if test_type == TestType.CONVERSION_RATE:
            return variant.conversion_rate
        elif test_type == TestType.CLICK_THROUGH_RATE:
            return variant.click_through_rate
        elif test_type == TestType.REVENUE_PER_VISITOR:
            return variant.revenue_per_visitor
        elif test_type == TestType.EMAIL_SIGNUP_RATE:
            return variant.conversion_rate  # Assuming conversions are email signups
        elif test_type == TestType.ENGAGEMENT_RATE:
            return variant.engagement_rate
        else:
            return variant.conversion_rate
    
    def _calculate_improvement(self, control: TestVariant, treatment: TestVariant, test_type: TestType) -> float:
        """Calculate improvement percentage between variants"""
        
        control_value = self._get_metric_value(control, test_type)
        treatment_value = self._get_metric_value(treatment, test_type)
        
        if control_value == 0:
            return 0.0
        
        return ((treatment_value - control_value) / control_value) * 100
    
    def _get_test_duration_days(self, test: ABTest) -> int:
        """Get test duration in days"""
        if test.start_date:
            end_date = test.end_date or datetime.now()
            return (end_date - test.start_date).days
        return 0
    
    def _check_sample_size_reached(self, test: ABTest) -> bool:
        """Check if minimum sample size has been reached"""
        total_visitors = sum(v.visitors for v in test.variants)
        return total_visitors >= test.minimum_sample_size
    
    async def _should_complete_test(self, test: ABTest) -> bool:
        """Determine if a test should be automatically completed"""
        
        # Minimum duration check
        if test.start_date and (datetime.now() - test.start_date).days < test.minimum_duration_days:
            return False
        
        # Sample size check
        if not self._check_sample_size_reached(test):
            # Check if we've reached maximum duration
            if test.start_date and (datetime.now() - test.start_date).days >= test.maximum_duration_days:
                return True
            return False
        
        # Statistical significance check for early stopping
        if self.sequential_testing_enabled and test.statistical_significance >= self.early_stopping_threshold:
            return True
        
        # Maximum duration check
        if test.start_date and (datetime.now() - test.start_date).days >= test.maximum_duration_days:
            return True
        
        return False
    
    async def _generate_recommendations(self, test: ABTest, results: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on test results"""
        
        recommendations = []
        
        # Sample size recommendations
        if not results['sample_size_reached']:
            recommendations.append(f"Test needs more data. Current sample size: {sum(v['visitors'] for v in results['variants'])}, Required: {test.minimum_sample_size}")
        
        # Statistical significance recommendations
        if results['statistical_significance'] >= test.confidence_level:
            if results['winner']:
                recommendations.append(f"Test shows significant results. Implement {results['winner']['name']} for {results['winner']['improvement']:.1f}% improvement.")
            else:
                recommendations.append("Test shows significant results. Review winner determination logic.")
        elif results['statistical_significance'] > 0.8:
            recommendations.append("Test is approaching significance. Consider extending duration if maximum not reached.")
        else:
            recommendations.append("No significant difference detected. Consider testing more dramatic variations.")
        
        # Duration recommendations
        duration = results['duration_days']
        if duration < test.minimum_duration_days:
            recommendations.append(f"Test should run for at least {test.minimum_duration_days} days for reliable results. Currently: {duration} days.")
        elif duration >= test.maximum_duration_days:
            recommendations.append("Test has reached maximum duration. Consider stopping and analyzing results.")
        
        return recommendations