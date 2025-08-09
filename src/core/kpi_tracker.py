"""
KPI Tracker - Advanced metrics collection, analysis, and reporting system.

Provides real-time tracking of key performance indicators, automated alerts,
trend analysis, and predictive insights for growth optimization.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
from collections import defaultdict, deque

from ..utils.logging import get_logger
from ..utils.exceptions import KPIError, DataValidationError


class KPIType(Enum):
    REVENUE = "revenue"
    CONVERSION_RATE = "conversion_rate"
    TRAFFIC = "traffic"
    ENGAGEMENT = "engagement"
    EMAIL_SUBSCRIBERS = "email_subscribers"
    SOCIAL_FOLLOWERS = "social_followers"
    COST_PER_ACQUISITION = "cost_per_acquisition"
    LIFETIME_VALUE = "lifetime_value"
    RETENTION_RATE = "retention_rate"
    CHURN_RATE = "churn_rate"


class AlertType(Enum):
    THRESHOLD_EXCEEDED = "threshold_exceeded"
    THRESHOLD_BELOW = "threshold_below"
    TREND_CHANGE = "trend_change"
    ANOMALY_DETECTED = "anomaly_detected"
    TARGET_MISSED = "target_missed"
    TARGET_ACHIEVED = "target_achieved"


class TimeFrame(Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


@dataclass
class KPIMetric:
    """Individual KPI metric data point"""
    id: str = field(default_factory=lambda: str(uuid4()))
    kpi_type: KPIType = KPIType.REVENUE
    value: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    source: str = ""
    channel: str = ""
    campaign_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class KPITarget:
    """KPI target configuration"""
    id: str = field(default_factory=lambda: str(uuid4()))
    kpi_type: KPIType = KPIType.REVENUE
    target_value: float = 0.0
    timeframe: TimeFrame = TimeFrame.MONTHLY
    start_date: datetime = field(default_factory=datetime.now)
    end_date: Optional[datetime] = None
    is_active: bool = True
    description: str = ""


@dataclass
class KPIAlert:
    """KPI alert configuration and state"""
    id: str = field(default_factory=lambda: str(uuid4()))
    kpi_type: KPIType = KPIType.REVENUE
    alert_type: AlertType = AlertType.THRESHOLD_EXCEEDED
    threshold_value: float = 0.0
    is_active: bool = True
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0
    description: str = ""
    channels: List[str] = field(default_factory=list)  # Notification channels


@dataclass
class KPIReport:
    """KPI analysis report"""
    id: str = field(default_factory=lambda: str(uuid4()))
    kpi_type: KPIType = KPIType.REVENUE
    timeframe: TimeFrame = TimeFrame.DAILY
    start_date: datetime = field(default_factory=datetime.now)
    end_date: datetime = field(default_factory=datetime.now)
    
    # Metrics
    current_value: float = 0.0
    previous_value: float = 0.0
    change_absolute: float = 0.0
    change_percentage: float = 0.0
    
    # Statistical analysis
    average: float = 0.0
    median: float = 0.0
    std_deviation: float = 0.0
    min_value: float = 0.0
    max_value: float = 0.0
    
    # Trend analysis
    trend_direction: str = "stable"  # "increasing", "decreasing", "stable"
    trend_strength: float = 0.0  # 0.0 to 1.0
    
    # Target tracking
    target_progress: float = 0.0  # Percentage toward target
    target_status: str = "on_track"  # "on_track", "behind", "ahead", "achieved"
    
    # Insights
    insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    
    generated_at: datetime = field(default_factory=datetime.now)


class KPITracker:
    """
    Advanced KPI tracking and analytics system for autonomous growth monitoring.
    
    Features:
    - Real-time metrics collection and aggregation
    - Automated threshold monitoring and alerting
    - Trend analysis and anomaly detection
    - Predictive insights and forecasting
    - Multi-channel reporting and dashboards
    - Target tracking and goal management
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Data storage
        self.metrics: Dict[str, List[KPIMetric]] = defaultdict(list)
        self.targets: Dict[str, KPITarget] = {}
        self.alerts: Dict[str, KPIAlert] = {}
        
        # Analysis cache
        self.analysis_cache: Dict[str, Any] = {}
        self.cache_ttl = 300  # 5 minutes
        
        # Real-time data queues for streaming analytics
        self.real_time_queues: Dict[KPIType, deque] = {
            kpi_type: deque(maxlen=1000) for kpi_type in KPIType
        }
        
        # Configuration
        self.anomaly_detection_enabled = True
        self.anomaly_threshold = 2.5  # Standard deviations
        self.trend_analysis_window = 14  # Days
        self.alert_cooldown = 3600  # 1 hour between same alert types
        
        self.logger.info("KPI Tracker initialized")
    
    async def record_metric(
        self,
        kpi_type: KPIType,
        value: float,
        source: str = "",
        channel: str = "",
        campaign_id: str = None,
        timestamp: datetime = None,
        metadata: Dict[str, Any] = None
    ) -> str:
        """Record a new KPI metric data point"""
        
        if value < 0 and kpi_type not in [KPIType.CHURN_RATE]:
            raise DataValidationError(f"Negative values not allowed for {kpi_type.value}")
        
        metric = KPIMetric(
            kpi_type=kpi_type,
            value=value,
            timestamp=timestamp or datetime.now(),
            source=source,
            channel=channel,
            campaign_id=campaign_id,
            metadata=metadata or {}
        )
        
        # Store in main metrics
        self.metrics[kpi_type.value].append(metric)
        
        # Add to real-time queue for streaming analytics
        self.real_time_queues[kpi_type].append(metric)
        
        # Check for alerts
        await self._check_alerts(metric)
        
        # Check for anomalies
        if self.anomaly_detection_enabled:
            await self._check_anomalies(metric)
        
        self.logger.debug(f"Recorded {kpi_type.value} metric: {value} from {source}")
        return metric.id
    
    async def set_target(
        self,
        kpi_type: KPIType,
        target_value: float,
        timeframe: TimeFrame,
        end_date: datetime = None,
        description: str = ""
    ) -> str:
        """Set a KPI target"""
        
        target = KPITarget(
            kpi_type=kpi_type,
            target_value=target_value,
            timeframe=timeframe,
            end_date=end_date,
            description=description
        )
        
        self.targets[target.id] = target
        
        self.logger.info(f"Set {kpi_type.value} target: {target_value} ({timeframe.value})")
        return target.id
    
    async def create_alert(
        self,
        kpi_type: KPIType,
        alert_type: AlertType,
        threshold_value: float,
        description: str = "",
        notification_channels: List[str] = None
    ) -> str:
        """Create a KPI alert"""
        
        alert = KPIAlert(
            kpi_type=kpi_type,
            alert_type=alert_type,
            threshold_value=threshold_value,
            description=description,
            channels=notification_channels or []
        )
        
        self.alerts[alert.id] = alert
        
        self.logger.info(f"Created {kpi_type.value} alert: {alert_type.value} at {threshold_value}")
        return alert.id
    
    async def generate_report(
        self,
        kpi_type: KPIType,
        timeframe: TimeFrame,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> KPIReport:
        """Generate comprehensive KPI analysis report"""
        
        # Set default date range
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            if timeframe == TimeFrame.DAILY:
                start_date = end_date - timedelta(days=1)
            elif timeframe == TimeFrame.WEEKLY:
                start_date = end_date - timedelta(weeks=1)
            elif timeframe == TimeFrame.MONTHLY:
                start_date = end_date - timedelta(days=30)
            else:
                start_date = end_date - timedelta(days=7)
        
        # Get metrics for the period
        metrics = self._get_metrics_for_period(kpi_type, start_date, end_date)
        
        if not metrics:
            return KPIReport(
                kpi_type=kpi_type,
                timeframe=timeframe,
                start_date=start_date,
                end_date=end_date,
                insights=["No data available for this period"]
            )
        
        # Calculate basic statistics
        values = [m.value for m in metrics]
        current_value = values[-1] if values else 0.0
        
        # Get previous period for comparison
        period_duration = end_date - start_date
        previous_start = start_date - period_duration
        previous_metrics = self._get_metrics_for_period(kpi_type, previous_start, start_date)
        previous_values = [m.value for m in previous_metrics]
        previous_value = statistics.mean(previous_values) if previous_values else 0.0
        
        # Calculate changes
        change_absolute = current_value - previous_value
        change_percentage = (change_absolute / previous_value * 100) if previous_value > 0 else 0.0
        
        # Statistical analysis
        average = statistics.mean(values)
        median = statistics.median(values)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0.0
        min_value = min(values)
        max_value = max(values)
        
        # Trend analysis
        trend_direction, trend_strength = self._analyze_trend(values)
        
        # Target tracking
        target_progress, target_status = await self._analyze_target_progress(kpi_type, current_value, timeframe)
        
        # Generate insights and recommendations
        insights = await self._generate_insights(kpi_type, values, change_percentage, trend_direction)
        recommendations = await self._generate_recommendations(kpi_type, current_value, trend_direction, target_status)
        
        report = KPIReport(
            kpi_type=kpi_type,
            timeframe=timeframe,
            start_date=start_date,
            end_date=end_date,
            current_value=current_value,
            previous_value=previous_value,
            change_absolute=change_absolute,
            change_percentage=change_percentage,
            average=average,
            median=median,
            std_deviation=std_dev,
            min_value=min_value,
            max_value=max_value,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            target_progress=target_progress,
            target_status=target_status,
            insights=insights,
            recommendations=recommendations
        )
        
        self.logger.info(f"Generated {kpi_type.value} report for {timeframe.value}")
        return report
    
    async def get_dashboard_data(self, timeframe: TimeFrame = TimeFrame.DAILY) -> Dict[str, Any]:
        """Get dashboard data for all KPIs"""
        
        dashboard = {
            'overview': {},
            'kpis': {},
            'alerts': [],
            'trends': {},
            'targets': {},
            'generated_at': datetime.now()
        }
        
        # Overview statistics
        dashboard['overview'] = {
            'total_metrics': sum(len(metrics) for metrics in self.metrics.values()),
            'active_alerts': len([a for a in self.alerts.values() if a.is_active]),
            'active_targets': len([t for t in self.targets.values() if t.is_active]),
            'timeframe': timeframe.value
        }
        
        # Individual KPI data
        for kpi_type in KPIType:
            if kpi_type.value in self.metrics and self.metrics[kpi_type.value]:
                report = await self.generate_report(kpi_type, timeframe)
                dashboard['kpis'][kpi_type.value] = {
                    'current_value': report.current_value,
                    'change_percentage': report.change_percentage,
                    'trend_direction': report.trend_direction,
                    'target_status': report.target_status,
                    'target_progress': report.target_progress
                }
        
        # Active alerts
        dashboard['alerts'] = [
            {
                'id': alert.id,
                'kpi_type': alert.kpi_type.value,
                'alert_type': alert.alert_type.value,
                'description': alert.description,
                'last_triggered': alert.last_triggered
            }
            for alert in self.alerts.values()
            if alert.is_active and alert.last_triggered
        ]
        
        # Trend summary
        for kpi_type in KPIType:
            if kpi_type.value in self.metrics and self.metrics[kpi_type.value]:
                recent_metrics = self.metrics[kpi_type.value][-30:]  # Last 30 data points
                if recent_metrics:
                    values = [m.value for m in recent_metrics]
                    trend_direction, trend_strength = self._analyze_trend(values)
                    dashboard['trends'][kpi_type.value] = {
                        'direction': trend_direction,
                        'strength': trend_strength
                    }
        
        return dashboard
    
    async def predict_kpi(
        self,
        kpi_type: KPIType,
        days_ahead: int = 30,
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        """Generate KPI predictions using trend analysis"""
        
        metrics = self.metrics.get(kpi_type.value, [])
        if len(metrics) < 7:  # Need at least a week of data
            return {
                'prediction': 0.0,
                'confidence_interval': (0.0, 0.0),
                'accuracy': 0.0,
                'error': "Insufficient data for prediction"
            }
        
        # Use recent data for prediction
        recent_metrics = metrics[-30:]  # Last 30 data points
        values = [m.value for m in recent_metrics]
        
        # Simple linear trend prediction
        # In production, would use more sophisticated time series models
        x = list(range(len(values)))
        
        # Calculate linear regression coefficients
        n = len(values)
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x_squared = sum(xi ** 2 for xi in x)
        
        # Calculate slope and intercept
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x_squared - sum_x ** 2)
        intercept = (sum_y - slope * sum_x) / n
        
        # Predict future value
        future_x = len(values) + days_ahead
        predicted_value = slope * future_x + intercept
        
        # Calculate prediction confidence interval (simplified)
        residuals = [values[i] - (slope * x[i] + intercept) for i in range(n)]
        mse = sum(r ** 2 for r in residuals) / n
        std_error = (mse ** 0.5)
        
        # Confidence interval (using t-distribution approximation)
        confidence_margin = 1.96 * std_error  # 95% confidence
        confidence_interval = (
            predicted_value - confidence_margin,
            predicted_value + confidence_margin
        )
        
        # Calculate model accuracy (R-squared)
        y_mean = statistics.mean(values)
        ss_tot = sum((y - y_mean) ** 2 for y in values)
        ss_res = sum(r ** 2 for r in residuals)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        prediction = {
            'kpi_type': kpi_type.value,
            'days_ahead': days_ahead,
            'prediction': predicted_value,
            'confidence_interval': confidence_interval,
            'accuracy': r_squared,
            'trend_slope': slope,
            'current_value': values[-1] if values else 0,
            'prediction_date': datetime.now() + timedelta(days=days_ahead)
        }
        
        self.logger.info(f"Generated {days_ahead}-day prediction for {kpi_type.value}: {predicted_value:.2f}")
        return prediction
    
    def _get_metrics_for_period(
        self, 
        kpi_type: KPIType, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[KPIMetric]:
        """Get metrics for a specific time period"""
        
        metrics = self.metrics.get(kpi_type.value, [])
        return [
            m for m in metrics
            if start_date <= m.timestamp <= end_date
        ]
    
    def _analyze_trend(self, values: List[float]) -> Tuple[str, float]:
        """Analyze trend direction and strength"""
        
        if len(values) < 3:
            return "stable", 0.0
        
        # Calculate linear regression slope
        n = len(values)
        x = list(range(n))
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x_squared = sum(xi ** 2 for xi in x)
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x_squared - sum_x ** 2)
        
        # Determine direction
        if abs(slope) < 0.01:  # Threshold for stable
            direction = "stable"
        elif slope > 0:
            direction = "increasing"
        else:
            direction = "decreasing"
        
        # Calculate strength (0.0 to 1.0)
        # Based on how consistent the trend is
        y_mean = statistics.mean(values)
        predicted = [slope * x[i] + (sum_y - slope * sum_x) / n for i in range(n)]
        ss_tot = sum((y - y_mean) ** 2 for y in values)
        ss_res = sum((values[i] - predicted[i]) ** 2 for i in range(n))
        
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        strength = max(0.0, min(1.0, r_squared))
        
        return direction, strength
    
    async def _analyze_target_progress(
        self, 
        kpi_type: KPIType, 
        current_value: float, 
        timeframe: TimeFrame
    ) -> Tuple[float, str]:
        """Analyze progress toward targets"""
        
        # Find active targets for this KPI
        active_targets = [
            t for t in self.targets.values()
            if t.kpi_type == kpi_type and t.is_active and t.timeframe == timeframe
        ]
        
        if not active_targets:
            return 0.0, "no_target"
        
        # Use the most recent target
        target = max(active_targets, key=lambda t: t.start_date)
        
        # Calculate progress percentage
        progress = (current_value / target.target_value * 100) if target.target_value > 0 else 0.0
        
        # Determine status
        if progress >= 100:
            status = "achieved"
        elif progress >= 80:
            status = "on_track"
        elif progress >= 50:
            status = "behind"
        else:
            status = "far_behind"
        
        return progress, status
    
    async def _generate_insights(
        self, 
        kpi_type: KPIType, 
        values: List[float], 
        change_percentage: float, 
        trend_direction: str
    ) -> List[str]:
        """Generate insights based on KPI analysis"""
        
        insights = []
        
        # Change-based insights
        if abs(change_percentage) > 20:
            direction = "increased" if change_percentage > 0 else "decreased"
            insights.append(f"{kpi_type.value.replace('_', ' ').title()} has {direction} by {abs(change_percentage):.1f}% compared to the previous period")
        
        # Trend insights
        if trend_direction != "stable":
            insights.append(f"Clear {trend_direction} trend detected in {kpi_type.value.replace('_', ' ')}")
        
        # Variability insights
        if len(values) > 1:
            std_dev = statistics.stdev(values)
            mean_val = statistics.mean(values)
            cv = (std_dev / mean_val) * 100 if mean_val > 0 else 0
            
            if cv > 30:
                insights.append(f"High variability detected in {kpi_type.value.replace('_', ' ')} (CV: {cv:.1f}%)")
            elif cv < 5:
                insights.append(f"{kpi_type.value.replace('_', ' ').title()} shows consistent performance (CV: {cv:.1f}%)")
        
        # KPI-specific insights
        if kpi_type == KPIType.CONVERSION_RATE:
            if values and values[-1] > 0.05:  # 5%
                insights.append("Excellent conversion rate - above industry average")
            elif values and values[-1] < 0.01:  # 1%
                insights.append("Conversion rate below industry benchmark - optimization needed")
        
        elif kpi_type == KPIType.COST_PER_ACQUISITION:
            if len(values) >= 2 and values[-1] < values[-2]:
                insights.append("Cost per acquisition improving - marketing efficiency increasing")
        
        return insights
    
    async def _generate_recommendations(
        self, 
        kpi_type: KPIType, 
        current_value: float, 
        trend_direction: str, 
        target_status: str
    ) -> List[str]:
        """Generate actionable recommendations"""
        
        recommendations = []
        
        # Target-based recommendations
        if target_status == "behind":
            recommendations.append(f"Increase efforts to improve {kpi_type.value.replace('_', ' ')} - currently behind target")
        elif target_status == "far_behind":
            recommendations.append(f"Critical: {kpi_type.value.replace('_', ' ')} significantly behind target - immediate action required")
        elif target_status == "achieved":
            recommendations.append(f"Target achieved for {kpi_type.value.replace('_', ' ')} - consider setting higher targets")
        
        # Trend-based recommendations
        if trend_direction == "decreasing":
            recommendations.append(f"Declining trend in {kpi_type.value.replace('_', ' ')} - investigate causes and implement improvements")
        elif trend_direction == "increasing":
            recommendations.append(f"Positive trend in {kpi_type.value.replace('_', ' ')} - analyze successful tactics for scaling")
        
        # KPI-specific recommendations
        if kpi_type == KPIType.CONVERSION_RATE and current_value < 0.02:
            recommendations.extend([
                "Test different landing page designs",
                "Optimize call-to-action buttons",
                "Review target audience alignment"
            ])
        
        elif kpi_type == KPIType.EMAIL_SUBSCRIBERS and trend_direction == "stable":
            recommendations.extend([
                "Create new lead magnets to attract subscribers",
                "Test different opt-in forms and placements",
                "Launch referral program for existing subscribers"
            ])
        
        elif kpi_type == KPIType.REVENUE and trend_direction == "decreasing":
            recommendations.extend([
                "Analyze customer churn patterns",
                "Review pricing strategy effectiveness",
                "Increase upselling and cross-selling efforts"
            ])
        
        return recommendations
    
    async def _check_alerts(self, metric: KPIMetric) -> None:
        """Check if metric triggers any alerts"""
        
        current_time = datetime.now()
        
        for alert in self.alerts.values():
            if not alert.is_active or alert.kpi_type != metric.kpi_type:
                continue
            
            # Check cooldown period
            if (alert.last_triggered and 
                (current_time - alert.last_triggered).total_seconds() < self.alert_cooldown):
                continue
            
            triggered = False
            
            if alert.alert_type == AlertType.THRESHOLD_EXCEEDED and metric.value > alert.threshold_value:
                triggered = True
            elif alert.alert_type == AlertType.THRESHOLD_BELOW and metric.value < alert.threshold_value:
                triggered = True
            
            if triggered:
                alert.last_triggered = current_time
                alert.trigger_count += 1
                await self._send_alert_notification(alert, metric)
    
    async def _check_anomalies(self, metric: KPIMetric) -> None:
        """Check for anomalies in metric values"""
        
        recent_metrics = self.metrics[metric.kpi_type.value][-30:]  # Last 30 data points
        
        if len(recent_metrics) < 10:  # Need enough data for anomaly detection
            return
        
        values = [m.value for m in recent_metrics[:-1]]  # Exclude current metric
        mean_val = statistics.mean(values)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0
        
        if std_dev > 0:
            z_score = abs(metric.value - mean_val) / std_dev
            
            if z_score > self.anomaly_threshold:
                # Create anomaly alert
                anomaly_alert = KPIAlert(
                    kpi_type=metric.kpi_type,
                    alert_type=AlertType.ANOMALY_DETECTED,
                    threshold_value=z_score,
                    description=f"Anomaly detected: value {metric.value} is {z_score:.1f} standard deviations from mean"
                )
                
                await self._send_alert_notification(anomaly_alert, metric)
                
                self.logger.warning(f"Anomaly detected in {metric.kpi_type.value}: {metric.value} (z-score: {z_score:.2f})")
    
    async def _send_alert_notification(self, alert: KPIAlert, metric: KPIMetric) -> None:
        """Send alert notification through configured channels"""
        
        notification_data = {
            'alert_id': alert.id,
            'kpi_type': alert.kpi_type.value,
            'alert_type': alert.alert_type.value,
            'current_value': metric.value,
            'threshold_value': alert.threshold_value,
            'timestamp': metric.timestamp,
            'description': alert.description,
            'source': metric.source,
            'channel': metric.channel
        }
        
        # In a real implementation, this would send notifications via:
        # - Email
        # - Slack
        # - SMS
        # - Webhook
        # - Dashboard alerts
        
        self.logger.warning(f"ALERT: {alert.alert_type.value} for {alert.kpi_type.value} - {alert.description}")
        
        # Log notification for now
        for channel in alert.channels:
            self.logger.info(f"Sending alert notification to {channel}: {notification_data}")