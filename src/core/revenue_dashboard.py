"""
Revenue Analytics Dashboard - Real-time revenue monitoring and reporting.

This module implements a comprehensive revenue analytics dashboard with real-time
metrics, interactive visualizations, performance tracking, and automated reporting
for complete revenue visibility and optimization insights.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from uuid import uuid4
import statistics
from collections import defaultdict, deque
import threading
import time

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, ValidationError


class MetricType(Enum):
    REVENUE = "revenue"
    CONVERSION_RATE = "conversion_rate"
    CUSTOMER_COUNT = "customer_count"
    AVERAGE_ORDER_VALUE = "average_order_value"
    CUSTOMER_LIFETIME_VALUE = "customer_lifetime_value"
    CHURN_RATE = "churn_rate"
    MONTHLY_RECURRING_REVENUE = "monthly_recurring_revenue"
    PROFIT_MARGIN = "profit_margin"


class TimeGranularity(Enum):
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


class AlertSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    SUCCESS = "success"


@dataclass
class MetricSnapshot:
    """Point-in-time metric value"""
    timestamp: datetime
    metric_type: MetricType
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def age_seconds(self) -> int:
        return int((datetime.now() - self.timestamp).total_seconds())


@dataclass
class RevenueAlert:
    """Revenue monitoring alert"""
    id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    message: str = ""
    severity: AlertSeverity = AlertSeverity.INFO
    metric_type: MetricType = MetricType.REVENUE
    
    # Alert conditions
    threshold_value: Optional[float] = None
    current_value: float = 0.0
    percentage_change: Optional[float] = None
    
    # Status
    is_active: bool = True
    acknowledged: bool = False
    resolved: bool = False
    
    # Timing
    triggered_at: datetime = field(default_factory=datetime.now)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    
    # Actions
    auto_actions_taken: List[str] = field(default_factory=list)
    manual_actions_required: List[str] = field(default_factory=list)


@dataclass
class DashboardWidget:
    """Dashboard widget configuration"""
    id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    widget_type: str = "metric"  # metric, chart, table, alert
    metric_type: MetricType = MetricType.REVENUE
    
    # Display configuration
    position: Tuple[int, int] = (0, 0)  # row, column
    size: Tuple[int, int] = (1, 1)  # height, width
    color_scheme: str = "default"
    
    # Data configuration
    time_range_hours: int = 24
    granularity: TimeGranularity = TimeGranularity.HOUR
    filters: Dict[str, Any] = field(default_factory=dict)
    
    # Visual settings
    show_trend: bool = True
    show_comparison: bool = True
    format_as_currency: bool = False
    decimal_places: int = 2
    
    # Update settings
    auto_refresh_seconds: int = 60
    last_updated: datetime = field(default_factory=datetime.now)
    
    is_active: bool = True


@dataclass
class PerformanceReport:
    """Generated performance report"""
    id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    report_type: str = "daily"  # daily, weekly, monthly, quarterly
    
    # Report period
    start_date: datetime = field(default_factory=datetime.now)
    end_date: datetime = field(default_factory=datetime.now)
    
    # Key metrics
    total_revenue: float = 0.0
    revenue_growth: float = 0.0
    conversion_rate: float = 0.0
    customer_acquisition_cost: float = 0.0
    customer_lifetime_value: float = 0.0
    
    # Insights and recommendations
    key_insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    performance_highlights: List[str] = field(default_factory=list)
    areas_for_improvement: List[str] = field(default_factory=list)
    
    # Data
    metrics_data: Dict[str, Any] = field(default_factory=dict)
    charts_data: Dict[str, Any] = field(default_factory=dict)
    
    # Generation info
    generated_at: datetime = field(default_factory=datetime.now)
    generated_by: str = "system"
    
    @property
    def report_period_days(self) -> int:
        return (self.end_date - self.start_date).days


class MetricsCollector:
    """Collects and aggregates revenue metrics"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.MetricsCollector")
        self.metric_history: Dict[MetricType, deque] = {
            metric_type: deque(maxlen=10000) for metric_type in MetricType
        }
    
    def record_metric(self, 
                     metric_type: MetricType, 
                     value: float,
                     metadata: Dict[str, Any] = None) -> None:
        """Record a metric value"""
        
        snapshot = MetricSnapshot(
            timestamp=datetime.now(),
            metric_type=metric_type,
            value=value,
            metadata=metadata or {}
        )
        
        self.metric_history[metric_type].append(snapshot)
        
        self.logger.debug(f"Recorded metric {metric_type.value}: {value}")
    
    def get_latest_metric(self, metric_type: MetricType) -> Optional[MetricSnapshot]:
        """Get the latest value for a metric"""
        
        history = self.metric_history.get(metric_type, deque())
        return history[-1] if history else None
    
    def get_metric_history(self, 
                          metric_type: MetricType,
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None,
                          limit: int = 1000) -> List[MetricSnapshot]:
        """Get historical metric data"""
        
        if not start_time:
            start_time = datetime.now() - timedelta(hours=24)
        if not end_time:
            end_time = datetime.now()
        
        history = self.metric_history.get(metric_type, deque())
        
        # Filter by time range
        filtered_history = [
            snapshot for snapshot in history
            if start_time <= snapshot.timestamp <= end_time
        ]
        
        # Apply limit
        return filtered_history[-limit:] if filtered_history else []
    
    def calculate_trend(self, 
                       metric_type: MetricType,
                       hours_back: int = 24) -> Dict[str, Any]:
        """Calculate trend for a metric"""
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours_back)
        
        history = self.get_metric_history(metric_type, start_time, end_time)
        
        if len(history) < 2:
            return {
                'trend_direction': 'insufficient_data',
                'trend_percentage': 0.0,
                'data_points': len(history)
            }
        
        # Calculate simple trend
        first_half = history[:len(history)//2]
        second_half = history[len(history)//2:]
        
        if not first_half or not second_half:
            return {
                'trend_direction': 'insufficient_data',
                'trend_percentage': 0.0,
                'data_points': len(history)
            }
        
        first_avg = statistics.mean([s.value for s in first_half])
        second_avg = statistics.mean([s.value for s in second_half])
        
        if first_avg == 0:
            trend_percentage = 0.0
        else:
            trend_percentage = ((second_avg - first_avg) / first_avg) * 100
        
        if trend_percentage > 5:
            trend_direction = 'increasing'
        elif trend_percentage < -5:
            trend_direction = 'decreasing'
        else:
            trend_direction = 'stable'
        
        return {
            'trend_direction': trend_direction,
            'trend_percentage': trend_percentage,
            'data_points': len(history),
            'first_period_avg': first_avg,
            'second_period_avg': second_avg
        }


class AlertManager:
    """Manages revenue monitoring alerts"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.AlertManager")
        self.alerts: List[RevenueAlert] = []
        self.alert_rules: List[Dict[str, Any]] = []
        
        # Default alert rules
        self._initialize_default_alerts()
    
    def add_alert_rule(self,
                      title: str,
                      metric_type: MetricType,
                      condition_type: str,  # threshold_low, threshold_high, percentage_change
                      threshold_value: float,
                      severity: AlertSeverity = AlertSeverity.WARNING,
                      auto_actions: List[str] = None) -> str:
        """Add a new alert rule"""
        
        rule_id = str(uuid4())
        rule = {
            'id': rule_id,
            'title': title,
            'metric_type': metric_type,
            'condition_type': condition_type,
            'threshold_value': threshold_value,
            'severity': severity,
            'auto_actions': auto_actions or [],
            'is_active': True
        }
        
        self.alert_rules.append(rule)
        
        self.logger.info(f"Added alert rule: {title}")
        return rule_id
    
    def check_alerts(self, metrics_collector: 'MetricsCollector') -> List[RevenueAlert]:
        """Check all alert rules against current metrics"""
        
        new_alerts = []
        
        for rule in self.alert_rules:
            if not rule['is_active']:
                continue
            
            try:
                alert = self._check_rule(rule, metrics_collector)
                if alert:
                    new_alerts.append(alert)
            except Exception as e:
                self.logger.error(f"Error checking alert rule {rule['title']}: {e}")
        
        # Add new alerts to the list
        self.alerts.extend(new_alerts)
        
        return new_alerts
    
    def get_active_alerts(self) -> List[RevenueAlert]:
        """Get all active (unresolved) alerts"""
        return [alert for alert in self.alerts if alert.is_active and not alert.resolved]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if not alert:
            return False
        
        alert.acknowledged = True
        alert.acknowledged_at = datetime.now()
        
        self.logger.info(f"Acknowledged alert: {alert.title}")
        return True
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        
        alert = next((a for a in self.alerts if a.id == alert_id), None)
        if not alert:
            return False
        
        alert.resolved = True
        alert.resolved_at = datetime.now()
        alert.is_active = False
        
        self.logger.info(f"Resolved alert: {alert.title}")
        return True
    
    def _initialize_default_alerts(self):
        """Initialize default alert rules"""
        
        default_rules = [
            {
                'title': 'Daily Revenue Drop',
                'metric_type': MetricType.REVENUE,
                'condition_type': 'percentage_drop',
                'threshold_value': 20.0,  # 20% drop
                'severity': AlertSeverity.CRITICAL,
                'auto_actions': ['send_notification', 'escalate_to_manager']
            },
            {
                'title': 'Low Conversion Rate',
                'metric_type': MetricType.CONVERSION_RATE,
                'condition_type': 'threshold_low',
                'threshold_value': 1.0,  # Below 1%
                'severity': AlertSeverity.WARNING,
                'auto_actions': ['review_funnel']
            },
            {
                'title': 'High Churn Rate',
                'metric_type': MetricType.CHURN_RATE,
                'condition_type': 'threshold_high',
                'threshold_value': 10.0,  # Above 10%
                'severity': AlertSeverity.CRITICAL,
                'auto_actions': ['trigger_retention_campaign']
            }
        ]
        
        for rule_config in default_rules:
            self.add_alert_rule(**rule_config)
    
    def _check_rule(self, rule: Dict[str, Any], metrics_collector: 'MetricsCollector') -> Optional[RevenueAlert]:
        """Check a specific alert rule"""
        
        metric_type = rule['metric_type']
        condition_type = rule['condition_type']
        threshold = rule['threshold_value']
        
        # Get current metric
        current_metric = metrics_collector.get_latest_metric(metric_type)
        if not current_metric:
            return None
        
        current_value = current_metric.value
        
        # Check if alert should trigger
        should_alert = False
        percentage_change = None
        
        if condition_type == 'threshold_low':
            should_alert = current_value < threshold
        elif condition_type == 'threshold_high':
            should_alert = current_value > threshold
        elif condition_type == 'percentage_drop':
            # Compare to previous day
            yesterday = datetime.now() - timedelta(hours=24)
            history = metrics_collector.get_metric_history(metric_type, yesterday - timedelta(hours=1), yesterday, 1)
            
            if history:
                previous_value = history[0].value
                if previous_value > 0:
                    percentage_change = ((current_value - previous_value) / previous_value) * 100
                    should_alert = percentage_change < -threshold  # Negative change exceeds threshold
        
        # Check if we already have an active alert for this rule
        existing_alert = next((a for a in self.alerts 
                             if a.title == rule['title'] 
                             and a.is_active 
                             and not a.resolved), None)
        
        if should_alert and not existing_alert:
            # Create new alert
            alert = RevenueAlert(
                title=rule['title'],
                message=f"{metric_type.value} alert triggered: {current_value}",
                severity=rule['severity'],
                metric_type=metric_type,
                threshold_value=threshold,
                current_value=current_value,
                percentage_change=percentage_change,
                auto_actions_taken=rule['auto_actions'].copy()
            )
            
            return alert
        elif not should_alert and existing_alert:
            # Auto-resolve alert if condition no longer met
            self.resolve_alert(existing_alert.id)
        
        return None


class ReportGenerator:
    """Generates automated performance reports"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.ReportGenerator")
        self.reports: List[PerformanceReport] = []
    
    def generate_daily_report(self, 
                            metrics_collector: 'MetricsCollector',
                            report_date: Optional[datetime] = None) -> PerformanceReport:
        """Generate daily performance report"""
        
        if not report_date:
            report_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        start_date = report_date
        end_date = report_date + timedelta(hours=24)
        
        # Collect metrics for the day
        revenue_history = metrics_collector.get_metric_history(
            MetricType.REVENUE, start_date, end_date
        )
        
        conversion_history = metrics_collector.get_metric_history(
            MetricType.CONVERSION_RATE, start_date, end_date
        )
        
        # Calculate key metrics
        total_revenue = sum(s.value for s in revenue_history)
        avg_conversion_rate = statistics.mean([s.value for s in conversion_history]) if conversion_history else 0
        
        # Compare to previous day
        prev_start = start_date - timedelta(days=1)
        prev_end = start_date
        
        prev_revenue_history = metrics_collector.get_metric_history(
            MetricType.REVENUE, prev_start, prev_end
        )
        
        prev_total_revenue = sum(s.value for s in prev_revenue_history)
        revenue_growth = ((total_revenue - prev_total_revenue) / prev_total_revenue * 100) if prev_total_revenue > 0 else 0
        
        # Generate insights
        insights = self._generate_daily_insights(total_revenue, revenue_growth, avg_conversion_rate)
        recommendations = self._generate_daily_recommendations(total_revenue, revenue_growth, avg_conversion_rate)
        
        report = PerformanceReport(
            title=f"Daily Performance Report - {report_date.strftime('%Y-%m-%d')}",
            report_type="daily",
            start_date=start_date,
            end_date=end_date,
            total_revenue=total_revenue,
            revenue_growth=revenue_growth,
            conversion_rate=avg_conversion_rate,
            key_insights=insights,
            recommendations=recommendations,
            metrics_data={
                'revenue_history': [{'timestamp': s.timestamp.isoformat(), 'value': s.value} for s in revenue_history],
                'conversion_history': [{'timestamp': s.timestamp.isoformat(), 'value': s.value} for s in conversion_history]
            }
        )
        
        self.reports.append(report)
        
        self.logger.info(f"Generated daily report for {report_date.strftime('%Y-%m-%d')}")
        return report
    
    def generate_weekly_report(self,
                             metrics_collector: 'MetricsCollector',
                             week_start: Optional[datetime] = None) -> PerformanceReport:
        """Generate weekly performance report"""
        
        if not week_start:
            # Start of current week (Monday)
            now = datetime.now()
            week_start = now - timedelta(days=now.weekday())
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        
        start_date = week_start
        end_date = week_start + timedelta(days=7)
        
        # Get weekly metrics aggregated by day
        daily_metrics = {}
        for i in range(7):
            day_start = start_date + timedelta(days=i)
            day_end = day_start + timedelta(hours=24)
            
            revenue_data = metrics_collector.get_metric_history(
                MetricType.REVENUE, day_start, day_end
            )
            
            daily_revenue = sum(s.value for s in revenue_data)
            daily_metrics[day_start.strftime('%A')] = {
                'revenue': daily_revenue,
                'data_points': len(revenue_data)
            }
        
        # Calculate totals
        total_revenue = sum(day['revenue'] for day in daily_metrics.values())
        
        # Compare to previous week
        prev_start = start_date - timedelta(days=7)
        prev_revenue_history = metrics_collector.get_metric_history(
            MetricType.REVENUE, prev_start, start_date
        )
        prev_total_revenue = sum(s.value for s in prev_revenue_history)
        
        revenue_growth = ((total_revenue - prev_total_revenue) / prev_total_revenue * 100) if prev_total_revenue > 0 else 0
        
        # Generate insights
        insights = self._generate_weekly_insights(daily_metrics, total_revenue, revenue_growth)
        recommendations = self._generate_weekly_recommendations(daily_metrics, total_revenue, revenue_growth)
        
        report = PerformanceReport(
            title=f"Weekly Performance Report - Week of {week_start.strftime('%Y-%m-%d')}",
            report_type="weekly",
            start_date=start_date,
            end_date=end_date,
            total_revenue=total_revenue,
            revenue_growth=revenue_growth,
            key_insights=insights,
            recommendations=recommendations,
            metrics_data={
                'daily_breakdown': daily_metrics
            }
        )
        
        self.reports.append(report)
        
        self.logger.info(f"Generated weekly report for week of {week_start.strftime('%Y-%m-%d')}")
        return report
    
    def _generate_daily_insights(self, 
                               total_revenue: float, 
                               revenue_growth: float, 
                               conversion_rate: float) -> List[str]:
        """Generate insights for daily report"""
        
        insights = []
        
        if total_revenue > 1000:
            insights.append(f"Strong revenue performance with ${total_revenue:.2f} generated today")
        elif total_revenue > 100:
            insights.append(f"Moderate revenue performance with ${total_revenue:.2f} generated today")
        else:
            insights.append(f"Low revenue performance with ${total_revenue:.2f} generated today")
        
        if revenue_growth > 20:
            insights.append(f"Exceptional revenue growth of {revenue_growth:.1f}% compared to yesterday")
        elif revenue_growth > 5:
            insights.append(f"Positive revenue growth of {revenue_growth:.1f}% compared to yesterday")
        elif revenue_growth < -10:
            insights.append(f"Concerning revenue decline of {revenue_growth:.1f}% compared to yesterday")
        
        if conversion_rate > 5:
            insights.append(f"High conversion rate of {conversion_rate:.2f}% indicates strong funnel performance")
        elif conversion_rate < 1:
            insights.append(f"Low conversion rate of {conversion_rate:.2f}% suggests funnel optimization needed")
        
        return insights
    
    def _generate_daily_recommendations(self, 
                                      total_revenue: float, 
                                      revenue_growth: float, 
                                      conversion_rate: float) -> List[str]:
        """Generate recommendations for daily report"""
        
        recommendations = []
        
        if revenue_growth < -10:
            recommendations.append("Investigate revenue decline - review recent changes to pricing or marketing")
            recommendations.append("Consider launching retention campaigns for at-risk customers")
        
        if conversion_rate < 2:
            recommendations.append("Focus on conversion rate optimization - test different landing pages")
            recommendations.append("Review and optimize the customer journey funnel")
        
        if total_revenue > 500:
            recommendations.append("Scale successful campaigns - increase budget for high-performing channels")
            recommendations.append("Consider upselling existing customers with complementary products")
        
        return recommendations
    
    def _generate_weekly_insights(self, 
                                daily_metrics: Dict[str, Dict[str, Any]], 
                                total_revenue: float, 
                                revenue_growth: float) -> List[str]:
        """Generate insights for weekly report"""
        
        insights = []
        
        # Find best and worst performing days
        if daily_metrics:
            best_day = max(daily_metrics.items(), key=lambda x: x[1]['revenue'])
            worst_day = min(daily_metrics.items(), key=lambda x: x[1]['revenue'])
            
            insights.append(f"Best performing day: {best_day[0]} with ${best_day[1]['revenue']:.2f}")
            insights.append(f"Lowest performing day: {worst_day[0]} with ${worst_day[1]['revenue']:.2f}")
        
        # Weekly performance assessment
        if total_revenue > 5000:
            insights.append(f"Strong weekly performance with ${total_revenue:.2f} total revenue")
        elif total_revenue > 1000:
            insights.append(f"Moderate weekly performance with ${total_revenue:.2f} total revenue")
        else:
            insights.append(f"Below target weekly performance with ${total_revenue:.2f} total revenue")
        
        if revenue_growth > 15:
            insights.append(f"Excellent week-over-week growth of {revenue_growth:.1f}%")
        elif revenue_growth < -5:
            insights.append(f"Week-over-week decline of {revenue_growth:.1f}% requires attention")
        
        return insights
    
    def _generate_weekly_recommendations(self, 
                                       daily_metrics: Dict[str, Dict[str, Any]], 
                                       total_revenue: float, 
                                       revenue_growth: float) -> List[str]:
        """Generate recommendations for weekly report"""
        
        recommendations = []
        
        if revenue_growth < 0:
            recommendations.append("Implement growth initiatives to reverse negative trend")
            recommendations.append("Analyze successful competitor strategies")
        
        # Day-specific recommendations
        if daily_metrics:
            weekend_revenue = daily_metrics.get('Saturday', {}).get('revenue', 0) + daily_metrics.get('Sunday', {}).get('revenue', 0)
            weekday_revenue = total_revenue - weekend_revenue
            
            if weekend_revenue < weekday_revenue * 0.2:  # Weekend less than 20% of weekday
                recommendations.append("Consider weekend-specific promotions to boost weekend sales")
        
        if total_revenue < 2000:
            recommendations.append("Focus on customer acquisition - increase marketing spend")
            recommendations.append("Launch referral program to leverage existing customers")
        
        return recommendations


class RevenueDashboard:
    """
    Real-time Revenue Analytics Dashboard
    
    Provides comprehensive revenue monitoring, alerting, and reporting
    with real-time metrics and automated insights.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Core components
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.report_generator = ReportGenerator()
        
        # Dashboard state
        self.widgets: Dict[str, DashboardWidget] = {}
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Background tasks
        self.monitoring_active = False
        self.monitoring_thread: Optional[threading.Thread] = None
        
        # Initialize default dashboard
        self._initialize_default_widgets()
        
        self.logger.info("Revenue Dashboard initialized")
    
    def start_monitoring(self):
        """Start background monitoring and alerting"""
        
        if self.monitoring_active:
            self.logger.warning("Monitoring already active")
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_worker, daemon=True)
        self.monitoring_thread.start()
        
        self.logger.info("Started revenue monitoring")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        
        self.monitoring_active = False
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5)
        
        self.logger.info("Stopped revenue monitoring")
    
    def record_revenue(self, amount: float, source: str = "", metadata: Dict[str, Any] = None):
        """Record a revenue event"""
        
        self.metrics_collector.record_metric(
            MetricType.REVENUE,
            amount,
            metadata={'source': source, **(metadata or {})}
        )
    
    def record_conversion(self, conversion_rate: float, source: str = "", metadata: Dict[str, Any] = None):
        """Record a conversion rate metric"""
        
        self.metrics_collector.record_metric(
            MetricType.CONVERSION_RATE,
            conversion_rate,
            metadata={'source': source, **(metadata or {})}
        )
    
    def record_customer_metric(self, metric_type: MetricType, value: float, metadata: Dict[str, Any] = None):
        """Record a customer-related metric"""
        
        if metric_type in [MetricType.CUSTOMER_COUNT, MetricType.CUSTOMER_LIFETIME_VALUE, MetricType.CHURN_RATE]:
            self.metrics_collector.record_metric(metric_type, value, metadata or {})
    
    def get_dashboard_data(self, session_id: str = None) -> Dict[str, Any]:
        """Get current dashboard data"""
        
        # Get latest metrics
        latest_metrics = {}
        for metric_type in MetricType:
            latest = self.metrics_collector.get_latest_metric(metric_type)
            if latest:
                latest_metrics[metric_type.value] = {
                    'value': latest.value,
                    'timestamp': latest.timestamp.isoformat(),
                    'age_seconds': latest.age_seconds
                }
        
        # Get trends
        trends = {}
        for metric_type in MetricType:
            trend = self.metrics_collector.calculate_trend(metric_type, 24)
            trends[metric_type.value] = trend
        
        # Get active alerts
        active_alerts = [asdict(alert) for alert in self.alert_manager.get_active_alerts()]
        
        # Get widget data
        widget_data = {}
        for widget_id, widget in self.widgets.items():
            if widget.is_active:
                widget_data[widget_id] = self._get_widget_data(widget)
        
        dashboard_data = {
            'timestamp': datetime.now().isoformat(),
            'latest_metrics': latest_metrics,
            'trends': trends,
            'active_alerts': active_alerts,
            'widgets': widget_data,
            'system_status': {
                'monitoring_active': self.monitoring_active,
                'total_metrics_collected': sum(len(history) for history in self.metrics_collector.metric_history.values()),
                'alerts_count': len(active_alerts)
            }
        }
        
        return dashboard_data
    
    def add_widget(self, widget_config: Dict[str, Any]) -> str:
        """Add a new dashboard widget"""
        
        widget = DashboardWidget(
            title=widget_config.get('title', 'New Widget'),
            widget_type=widget_config.get('widget_type', 'metric'),
            metric_type=MetricType(widget_config.get('metric_type', 'revenue')),
            position=tuple(widget_config.get('position', [0, 0])),
            size=tuple(widget_config.get('size', [1, 1])),
            time_range_hours=widget_config.get('time_range_hours', 24),
            granularity=TimeGranularity(widget_config.get('granularity', 'hour')),
            auto_refresh_seconds=widget_config.get('auto_refresh_seconds', 60)
        )
        
        self.widgets[widget.id] = widget
        
        self.logger.info(f"Added dashboard widget: {widget.title}")
        return widget.id
    
    def generate_report(self, report_type: str = "daily", report_date: Optional[datetime] = None) -> str:
        """Generate a performance report"""
        
        if report_type == "daily":
            report = self.report_generator.generate_daily_report(self.metrics_collector, report_date)
        elif report_type == "weekly":
            report = self.report_generator.generate_weekly_report(self.metrics_collector, report_date)
        else:
            raise ValidationError(f"Unsupported report type: {report_type}")
        
        return report.id
    
    def get_report(self, report_id: str) -> Optional[PerformanceReport]:
        """Get a generated report"""
        
        return next((r for r in self.report_generator.reports if r.id == report_id), None)
    
    def get_alerts_summary(self) -> Dict[str, Any]:
        """Get summary of alerts"""
        
        active_alerts = self.alert_manager.get_active_alerts()
        
        summary = {
            'total_active': len(active_alerts),
            'by_severity': {
                'critical': len([a for a in active_alerts if a.severity == AlertSeverity.CRITICAL]),
                'warning': len([a for a in active_alerts if a.severity == AlertSeverity.WARNING]),
                'info': len([a for a in active_alerts if a.severity == AlertSeverity.INFO])
            },
            'unacknowledged': len([a for a in active_alerts if not a.acknowledged]),
            'oldest_alert': min([a.triggered_at for a in active_alerts]) if active_alerts else None,
            'recent_alerts': sorted(active_alerts, key=lambda x: x.triggered_at, reverse=True)[:5]
        }
        
        return summary
    
    def _initialize_default_widgets(self):
        """Initialize default dashboard widgets"""
        
        default_widgets = [
            {
                'title': 'Total Revenue (24h)',
                'widget_type': 'metric',
                'metric_type': 'revenue',
                'position': [0, 0],
                'size': [1, 2],
                'format_as_currency': True
            },
            {
                'title': 'Conversion Rate Trend',
                'widget_type': 'chart',
                'metric_type': 'conversion_rate',
                'position': [0, 2],
                'size': [2, 2],
                'time_range_hours': 48
            },
            {
                'title': 'Customer Count',
                'widget_type': 'metric',
                'metric_type': 'customer_count',
                'position': [1, 0],
                'size': [1, 1]
            },
            {
                'title': 'Average Order Value',
                'widget_type': 'metric',
                'metric_type': 'average_order_value',
                'position': [1, 1],
                'size': [1, 1],
                'format_as_currency': True
            }
        ]
        
        for widget_config in default_widgets:
            self.add_widget(widget_config)
    
    def _get_widget_data(self, widget: DashboardWidget) -> Dict[str, Any]:
        """Get data for a specific widget"""
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=widget.time_range_hours)
        
        # Get metric history
        history = self.metrics_collector.get_metric_history(
            widget.metric_type, start_time, end_time
        )
        
        # Get latest value
        latest = self.metrics_collector.get_latest_metric(widget.metric_type)
        current_value = latest.value if latest else 0
        
        # Calculate trend
        trend = self.metrics_collector.calculate_trend(widget.metric_type, widget.time_range_hours)
        
        widget_data = {
            'id': widget.id,
            'title': widget.title,
            'type': widget.widget_type,
            'current_value': current_value,
            'formatted_value': f"${current_value:.2f}" if widget.format_as_currency else f"{current_value:.{widget.decimal_places}f}",
            'trend': trend,
            'last_updated': widget.last_updated.isoformat(),
            'data_points': len(history)
        }
        
        # Add time series data for charts
        if widget.widget_type == 'chart' and history:
            widget_data['time_series'] = [
                {
                    'timestamp': snapshot.timestamp.isoformat(),
                    'value': snapshot.value
                }
                for snapshot in history
            ]
        
        return widget_data
    
    def _monitoring_worker(self):
        """Background worker for monitoring and alerting"""
        
        self.logger.info("Started monitoring worker")
        
        while self.monitoring_active:
            try:
                # Check for alerts
                new_alerts = self.alert_manager.check_alerts(self.metrics_collector)
                
                if new_alerts:
                    self.logger.info(f"Generated {len(new_alerts)} new alerts")
                    
                    # Process auto-actions for new alerts
                    for alert in new_alerts:
                        self._process_alert_actions(alert)
                
                # Sleep for monitoring interval
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error in monitoring worker: {e}")
                time.sleep(30)  # Shorter sleep on error
        
        self.logger.info("Monitoring worker stopped")
    
    def _process_alert_actions(self, alert: RevenueAlert):
        """Process automatic actions for an alert"""
        
        for action in alert.auto_actions_taken:
            try:
                if action == 'send_notification':
                    self.logger.warning(f"ALERT: {alert.title} - {alert.message}")
                elif action == 'escalate_to_manager':
                    self.logger.critical(f"ESCALATION: {alert.title} requires immediate attention")
                elif action == 'trigger_retention_campaign':
                    self.logger.info(f"AUTO-ACTION: Triggering retention campaign due to {alert.title}")
                
            except Exception as e:
                self.logger.error(f"Error processing alert action {action}: {e}")