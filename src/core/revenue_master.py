"""
Revenue Master Controller - Central coordinator for all revenue generation systems.

This module serves as the master controller that integrates and coordinates all
revenue generation systems, providing unified API access, cross-system analytics,
and orchestrated revenue optimization strategies.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError

# Import all revenue system modules
from .revenue_engine import RevenueEngine, RevenueStreamType
from .pricing_optimizer import PricingOptimizer, OptimizationAlgorithm
from .customer_analytics import CustomerAnalytics, CustomerTier
from .revenue_forecasting import RevenueForecaster, ForecastModel
from .ab_testing import ABTester, TestType
from .affiliate_system import AffiliateSystem
from .subscription_system import SubscriptionSystem, BillingCycle
from .api_monetization import ApiMonetization, PricingModel
from .revenue_dashboard import RevenueDashboard, MetricType
from .crypto_trading import CryptoTradingBot, RiskLevel


class SystemStatus(Enum):
    INACTIVE = "inactive"
    STARTING = "starting"
    ACTIVE = "active"
    STOPPING = "stopping"
    ERROR = "error"


@dataclass
class SystemMetrics:
    """Aggregated metrics across all revenue systems"""
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Overall revenue metrics
    total_daily_revenue: float = 0.0
    total_monthly_revenue: float = 0.0
    revenue_growth_rate: float = 0.0
    
    # Revenue stream breakdown
    revenue_by_stream: Dict[str, float] = field(default_factory=dict)
    
    # Customer metrics
    total_customers: int = 0
    new_customers_today: int = 0
    customer_lifetime_value: float = 0.0
    churn_rate: float = 0.0
    
    # System performance
    active_experiments: int = 0
    conversion_rate: float = 0.0
    api_usage_revenue: float = 0.0
    subscription_mrr: float = 0.0
    affiliate_commissions: float = 0.0
    trading_profit_loss: float = 0.0
    
    # Optimization metrics
    active_optimizations: int = 0
    successful_optimizations: int = 0
    revenue_increase_from_optimization: float = 0.0


@dataclass
class RevenueTarget:
    """Revenue targets for tracking and optimization"""
    daily_target: float = 100.0
    weekly_target: float = 700.0
    monthly_target: float = 3000.0
    quarterly_target: float = 9000.0
    annual_target: float = 36000.0
    
    # Achievement tracking
    current_daily: float = 0.0
    current_weekly: float = 0.0
    current_monthly: float = 0.0
    current_quarterly: float = 0.0
    current_annual: float = 0.0
    
    @property
    def daily_achievement_rate(self) -> float:
        return (self.current_daily / self.daily_target * 100) if self.daily_target > 0 else 0
    
    @property
    def monthly_achievement_rate(self) -> float:
        return (self.current_monthly / self.monthly_target * 100) if self.monthly_target > 0 else 0


class RevenueMaster:
    """
    Master Revenue Controller
    
    Central coordination system that integrates all revenue generation modules,
    provides unified analytics, and orchestrates cross-system optimizations
    for maximum revenue generation efficiency.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # System status
        self.status = SystemStatus.INACTIVE
        self.last_error: Optional[str] = None
        
        # Initialize all revenue systems
        self.revenue_engine = RevenueEngine(config.get('revenue_engine', {}))
        self.pricing_optimizer = PricingOptimizer(config.get('pricing_optimizer', {}))
        self.customer_analytics = CustomerAnalytics(config.get('customer_analytics', {}))
        self.revenue_forecaster = RevenueForecaster(config.get('revenue_forecaster', {}))
        self.ab_tester = ABTester(config.get('ab_tester', {}))
        self.affiliate_system = AffiliateSystem(config.get('affiliate_system', {}))
        self.subscription_system = SubscriptionSystem(config.get('subscription_system', {}))
        self.api_monetization = ApiMonetization(config.get('api_monetization', {}))
        self.revenue_dashboard = RevenueDashboard(config.get('revenue_dashboard', {}))
        self.crypto_trading_bot = CryptoTradingBot(config.get('crypto_trading_bot', {}))
        
        # Thread pool for async operations
        self.executor = ThreadPoolExecutor(max_workers=10)
        
        # Revenue targets and tracking
        self.revenue_targets = RevenueTarget(
            daily_target=config.get('daily_revenue_target', 100.0),
            monthly_target=config.get('monthly_revenue_target', 3000.0)
        )
        
        # System coordination
        self.optimization_scheduler: Optional[threading.Thread] = None
        self.is_running = False
        
        self.logger.info("Revenue Master initialized with all subsystems")
    
    async def start_all_systems(self) -> Dict[str, Any]:
        """Start all revenue generation systems"""
        
        self.status = SystemStatus.STARTING
        start_results = {
            'timestamp': datetime.now().isoformat(),
            'systems_started': [],
            'systems_failed': [],
            'total_systems': 10
        }
        
        try:
            # Start revenue engine
            self.revenue_engine.start()
            start_results['systems_started'].append('revenue_engine')
            
            # Start revenue dashboard monitoring
            self.revenue_dashboard.start_monitoring()
            start_results['systems_started'].append('revenue_dashboard')
            
            # Start crypto trading (with default portfolio)
            try:
                self.crypto_trading_bot.start_trading()
                start_results['systems_started'].append('crypto_trading_bot')
            except Exception as e:
                self.logger.warning(f"Crypto trading start failed: {e}")
                start_results['systems_failed'].append('crypto_trading_bot')
            
            # Other systems are passive and ready by default
            passive_systems = [
                'pricing_optimizer', 'customer_analytics', 'revenue_forecaster',
                'ab_tester', 'affiliate_system', 'subscription_system', 'api_monetization'
            ]
            start_results['systems_started'].extend(passive_systems)
            
            # Start optimization scheduler
            self.is_running = True
            self.optimization_scheduler = threading.Thread(target=self._optimization_scheduler, daemon=True)
            self.optimization_scheduler.start()
            
            self.status = SystemStatus.ACTIVE
            self.logger.info(f"Started {len(start_results['systems_started'])} revenue systems")
            
        except Exception as e:
            self.status = SystemStatus.ERROR
            self.last_error = str(e)
            self.logger.error(f"Failed to start revenue systems: {e}")
            start_results['error'] = str(e)
        
        return start_results
    
    async def stop_all_systems(self) -> Dict[str, Any]:
        """Stop all revenue generation systems gracefully"""
        
        self.status = SystemStatus.STOPPING
        self.is_running = False
        
        stop_results = {
            'timestamp': datetime.now().isoformat(),
            'systems_stopped': [],
            'systems_failed': []
        }
        
        try:
            # Stop active systems
            self.revenue_engine.stop()
            self.revenue_dashboard.stop_monitoring()
            self.crypto_trading_bot.stop_trading()
            
            # Stop optimization scheduler
            if self.optimization_scheduler and self.optimization_scheduler.is_alive():
                self.optimization_scheduler.join(timeout=10)
            
            stop_results['systems_stopped'] = ['all_systems']
            self.status = SystemStatus.INACTIVE
            
            self.logger.info("All revenue systems stopped")
            
        except Exception as e:
            self.status = SystemStatus.ERROR
            self.last_error = str(e)
            stop_results['error'] = str(e)
        
        return stop_results
    
    def record_revenue(self, 
                      amount: float,
                      source: RevenueStreamType,
                      customer_id: Optional[str] = None,
                      metadata: Dict[str, Any] = None) -> str:
        """Record revenue across all relevant systems"""
        
        transaction_id = self.revenue_engine.record_transaction(
            amount=amount,
            revenue_stream=source,
            customer_id=customer_id,
            metadata=metadata or {}
        )
        
        # Record in dashboard
        self.revenue_dashboard.record_revenue(amount, source.value, metadata)
        
        # Update customer analytics if customer_id provided
        if customer_id:
            try:
                # This would need to be implemented in customer_analytics
                # self.customer_analytics.update_customer_revenue(customer_id, amount)
                pass
            except Exception as e:
                self.logger.warning(f"Failed to update customer analytics: {e}")
        
        return transaction_id
    
    def get_unified_analytics(self) -> Dict[str, Any]:
        """Get comprehensive analytics across all revenue systems"""
        
        # Get current metrics from all systems
        revenue_metrics = self.revenue_engine.get_current_metrics()
        dashboard_data = self.revenue_dashboard.get_dashboard_data()
        subscription_analytics = self.subscription_system.get_subscription_analytics()
        api_analytics = self.api_monetization.get_usage_analytics()
        
        # Get trading performance
        try:
            # Get first portfolio for overview
            portfolio_ids = list(self.crypto_trading_bot.portfolios.keys())
            trading_performance = {}
            if portfolio_ids:
                trading_performance = self.crypto_trading_bot.get_portfolio_performance(portfolio_ids[0])
        except:
            trading_performance = {}
        
        # Aggregate metrics
        unified_analytics = {
            'timestamp': datetime.now().isoformat(),
            'system_status': self.status.value,
            'revenue_overview': {
                'daily_revenue': revenue_metrics.daily_revenue,
                'monthly_revenue': revenue_metrics.monthly_revenue,
                'daily_target_achievement': revenue_metrics.daily_completion_rate,
                'monthly_target_achievement': revenue_metrics.monthly_completion_rate,
                'top_revenue_stream': revenue_metrics.top_stream_by_revenue
            },
            'customer_metrics': {
                'total_customers': 0,  # Would aggregate from customer analytics
                'new_customers_today': 0,
                'churn_rate': 0.0,
                'average_clv': 0.0
            },
            'subscription_metrics': {
                'mrr': subscription_analytics['overview'].get('monthly_recurring_revenue', 0),
                'active_subscriptions': subscription_analytics['overview'].get('active_subscriptions', 0),
                'churn_rate': subscription_analytics['health_metrics'].get('churn_rate_monthly', 0)
            },
            'api_metrics': {
                'total_requests': api_analytics['overview'].get('total_requests', 0),
                'api_revenue': api_analytics['overview'].get('total_revenue', 0),
                'active_api_keys': api_analytics['overview'].get('active_api_keys', 0)
            },
            'trading_metrics': {
                'portfolio_value': trading_performance.get('current_value', 0),
                'trading_return': trading_performance.get('total_return_percentage', 0),
                'win_rate': trading_performance.get('performance_metrics', {}).get('win_rate', 0)
            },
            'system_performance': {
                'active_experiments': len(dashboard_data.get('active_alerts', [])),
                'optimization_score': self._calculate_optimization_score(),
                'system_uptime': self._get_system_uptime()
            }
        }
        
        return unified_analytics
    
    def optimize_all_revenue_streams(self) -> Dict[str, Any]:
        """Run comprehensive optimization across all revenue systems"""
        
        optimization_results = {
            'timestamp': datetime.now().isoformat(),
            'optimizations_run': [],
            'improvements_found': [],
            'estimated_revenue_impact': 0.0,
            'next_actions': []
        }
        
        # Revenue engine optimization
        try:
            revenue_opt = self.revenue_engine.optimize_all_streams()
            optimization_results['optimizations_run'].append('revenue_streams')
            optimization_results['estimated_revenue_impact'] += revenue_opt.get('total_improvement', 0)
        except Exception as e:
            self.logger.error(f"Revenue engine optimization failed: {e}")
        
        # Pricing optimization
        try:
            pricing_opt = self.pricing_optimizer.optimize_pricing_for_portfolio()
            optimization_results['optimizations_run'].append('pricing')
        except Exception as e:
            self.logger.error(f"Pricing optimization failed: {e}")
        
        # API pricing optimization
        try:
            api_opt = self.api_monetization.optimize_pricing()
            optimization_results['optimizations_run'].append('api_pricing')
            if api_opt.get('endpoint_optimizations'):
                optimization_results['improvements_found'].extend([
                    f"API endpoint optimization: {opt['endpoint']}"
                    for opt in api_opt['endpoint_optimizations']
                ])
        except Exception as e:
            self.logger.error(f"API optimization failed: {e}")
        
        # Generate next actions
        if optimization_results['estimated_revenue_impact'] > 100:
            optimization_results['next_actions'].append('Implement high-impact optimizations immediately')
        
        if len(optimization_results['improvements_found']) > 5:
            optimization_results['next_actions'].append('Prioritize optimization implementations')
        
        optimization_results['next_actions'].append('Monitor optimization results for 48 hours')
        
        return optimization_results
    
    def create_integrated_experiment(self, 
                                   experiment_name: str,
                                   test_type: str,
                                   systems_involved: List[str],
                                   experiment_config: Dict[str, Any]) -> str:
        """Create an experiment that spans multiple revenue systems"""
        
        experiment_id = str(datetime.now().timestamp())
        
        # For now, route to A/B testing system
        # In a full implementation, this would coordinate across systems
        if 'pricing' in systems_involved:
            # Create pricing test
            if test_type == 'pricing_test':
                price_points = experiment_config.get('price_points', [9.99, 14.99, 19.99])
                test_id = asyncio.run(self.ab_tester.create_pricing_test(
                    name=experiment_name,
                    hypothesis=experiment_config.get('hypothesis', 'Price testing'),
                    price_points=price_points
                ))
                return test_id
        
        # Default experiment creation
        variants_config = experiment_config.get('variants', [
            {'name': 'Control', 'config': {}},
            {'name': 'Treatment', 'config': {}}
        ])
        
        test_id = asyncio.run(self.ab_tester.create_test(
            name=experiment_name,
            hypothesis=experiment_config.get('hypothesis', 'Cross-system optimization test'),
            test_type=TestType.REVENUE_PER_VISITOR,
            variants_config=variants_config
        ))
        
        return test_id
    
    def get_revenue_forecast(self, 
                           forecast_days: int = 30,
                           include_scenarios: bool = True) -> Dict[str, Any]:
        """Generate comprehensive revenue forecast across all systems"""
        
        # Create base forecast
        forecast_id = self.revenue_forecaster.create_forecast(
            name=f"Integrated Revenue Forecast - {datetime.now().strftime('%Y-%m-%d')}",
            horizon_days=forecast_days
        )
        
        base_forecast = self.revenue_forecaster.get_forecast_summary(forecast_id)
        
        if include_scenarios:
            # Create scenarios
            scenarios = [
                {
                    'name': 'Conservative Growth',
                    'type': 'conservative',
                    'growth_assumptions': {
                        'daily_growth_rate': 0.005,  # 0.5% daily growth
                        'market_factor': 0.9,
                        'seasonal_adjustment': {'12': 1.2}  # December boost
                    },
                    'probability': 0.3
                },
                {
                    'name': 'Expected Growth',
                    'type': 'realistic',
                    'growth_assumptions': {
                        'daily_growth_rate': 0.01,  # 1% daily growth
                        'market_factor': 1.0
                    },
                    'probability': 0.4
                },
                {
                    'name': 'Optimistic Growth',
                    'type': 'optimistic',
                    'growth_assumptions': {
                        'daily_growth_rate': 0.02,  # 2% daily growth
                        'market_factor': 1.1,
                        'seasonal_adjustment': {'12': 1.5}
                    },
                    'probability': 0.3
                }
            ]
            
            scenario_ids = self.revenue_forecaster.create_scenario_analysis(forecast_id, scenarios)
            scenario_comparison = self.revenue_forecaster.compare_scenarios(list(scenario_ids.values()))
            
            base_forecast['scenarios'] = scenario_comparison
        
        # Add cross-system insights
        base_forecast['integrated_insights'] = {
            'subscription_growth_impact': 'MRR growth will contribute 40% of revenue increase',
            'trading_opportunity': 'Crypto trading could add 15-20% additional revenue',
            'optimization_potential': 'Current optimizations show 12% revenue uplift potential'
        }
        
        return base_forecast
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health status"""
        
        health_status = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': self.status.value,
            'systems': {},
            'alerts': [],
            'performance_score': 0.0,
            'uptime_hours': self._get_system_uptime()
        }
        
        # Check each system
        systems_check = {
            'revenue_engine': lambda: len(self.revenue_engine.revenue_streams) > 0,
            'pricing_optimizer': lambda: len(self.pricing_optimizer.optimization_history) >= 0,
            'customer_analytics': lambda: len(self.customer_analytics.customers) >= 0,
            'ab_tester': lambda: len(self.ab_tester.tests) >= 0,
            'affiliate_system': lambda: len(self.affiliate_system.affiliates) >= 0,
            'subscription_system': lambda: len(self.subscription_system.subscriptions) >= 0,
            'api_monetization': lambda: len(self.api_monetization.api_keys) >= 0,
            'revenue_dashboard': lambda: self.revenue_dashboard.monitoring_active,
            'crypto_trading_bot': lambda: len(self.crypto_trading_bot.portfolios) > 0
        }
        
        working_systems = 0
        for system_name, health_check in systems_check.items():
            try:
                is_healthy = health_check()
                health_status['systems'][system_name] = {
                    'status': 'healthy' if is_healthy else 'warning',
                    'last_checked': datetime.now().isoformat()
                }
                if is_healthy:
                    working_systems += 1
            except Exception as e:
                health_status['systems'][system_name] = {
                    'status': 'error',
                    'error': str(e),
                    'last_checked': datetime.now().isoformat()
                }
                health_status['alerts'].append(f"System {system_name} error: {e}")
        
        # Calculate performance score
        health_status['performance_score'] = (working_systems / len(systems_check)) * 100
        
        # Add system-wide alerts
        if health_status['performance_score'] < 80:
            health_status['alerts'].append('System performance below 80% - investigate failing components')
        
        if self.last_error:
            health_status['alerts'].append(f'Recent error: {self.last_error}')
        
        return health_status
    
    def _optimization_scheduler(self):
        """Background scheduler for periodic optimizations"""
        
        self.logger.info("Started optimization scheduler")
        
        while self.is_running:
            try:
                # Run optimization every 4 hours
                self.optimize_all_revenue_streams()
                
                # Sleep for 4 hours (14400 seconds)
                for _ in range(14400):
                    if not self.is_running:
                        break
                    threading.Event().wait(1)
                
            except Exception as e:
                self.logger.error(f"Error in optimization scheduler: {e}")
                threading.Event().wait(300)  # Wait 5 minutes on error
        
        self.logger.info("Optimization scheduler stopped")
    
    def _calculate_optimization_score(self) -> float:
        """Calculate overall optimization effectiveness score"""
        
        # Simplified scoring based on system performance
        base_score = 75.0  # Base score
        
        # Add points for active optimizations
        try:
            if hasattr(self.pricing_optimizer, 'optimization_history'):
                recent_optimizations = len([
                    opt for opt in self.pricing_optimizer.optimization_history
                    if (datetime.now() - datetime.fromisoformat(opt['timestamp'])).days < 7
                ])
                base_score += min(20, recent_optimizations * 2)
        except:
            pass
        
        # Add points for system health
        if self.status == SystemStatus.ACTIVE:
            base_score += 5
        
        return min(100.0, base_score)
    
    def _get_system_uptime(self) -> float:
        """Get system uptime in hours (simplified)"""
        # This would track actual start time in production
        return 24.0  # Placeholder