"""
Analytics Integration - Centralized data collection and analysis.

Aggregates data from all marketing channels and provides unified analytics and insights.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json
import statistics

import httpx
import pandas as pd
import numpy as np
from scipy import stats

from ..utils.logging import get_logger
from ..utils.exceptions import IntegrationError, ValidationError


class MetricType(Enum):
    TRAFFIC = "traffic"
    ENGAGEMENT = "engagement"
    CONVERSION = "conversion"
    REVENUE = "revenue"
    SOCIAL = "social"
    EMAIL = "email"


class DataSource(Enum):
    GOOGLE_ANALYTICS = "google_analytics"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    EMAIL_MARKETING = "email_marketing"
    WEBSITE = "website"
    SALES = "sales"
    CUSTOM = "custom"


@dataclass
class MetricData:
    """Standardized metric data structure"""
    source: DataSource
    metric_type: MetricType
    name: str
    value: Union[int, float]
    timestamp: datetime
    dimensions: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DashboardWidget:
    """Dashboard widget configuration"""
    id: str
    title: str
    widget_type: str  # chart, kpi, table, etc.
    data_query: Dict[str, Any]
    visualization_config: Dict[str, Any]
    refresh_interval: int = 300  # seconds


@dataclass
class Alert:
    """Performance alert configuration"""
    id: str
    name: str
    condition: str
    threshold: Union[int, float]
    comparison: str  # gt, lt, eq, etc.
    metric: str
    is_active: bool = True
    last_triggered: Optional[datetime] = None


class Analytics:
    """
    Centralized analytics platform for growth operations.
    
    Provides methods for:
    - Multi-channel data collection
    - Real-time dashboard generation
    - Performance alerts and monitoring
    - Predictive analytics and forecasting
    - Attribution analysis and optimization
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger(__name__)
        
        # Data storage (in production, would use proper database)
        self.metrics_data: List[MetricData] = []
        self.active_alerts: List[Alert] = []
        self.dashboard_widgets: List[DashboardWidget] = []
        
        # Analytics configuration
        self.collection_interval = config.get('collection_interval', 300)  # 5 minutes
        self.retention_days = config.get('data_retention_days', 90)
        
        self._initialize_default_alerts()
        self._initialize_default_dashboard()
    
    def _initialize_default_alerts(self) -> None:
        """Initialize default performance alerts"""
        default_alerts = [
            Alert(
                id="low_conversion_rate",
                name="Low Conversion Rate Alert",
                condition="conversion_rate < threshold",
                threshold=0.02,
                comparison="lt",
                metric="conversion_rate"
            ),
            Alert(
                id="high_bounce_rate",
                name="High Bounce Rate Alert", 
                condition="bounce_rate > threshold",
                threshold=0.70,
                comparison="gt",
                metric="bounce_rate"
            ),
            Alert(
                id="low_email_open_rate",
                name="Low Email Open Rate Alert",
                condition="email_open_rate < threshold",
                threshold=0.20,
                comparison="lt",
                metric="email_open_rate"
            )
        ]
        
        self.active_alerts.extend(default_alerts)
        self.logger.info(f"Initialized {len(default_alerts)} default alerts")
    
    def _initialize_default_dashboard(self) -> None:
        """Initialize default dashboard widgets"""
        default_widgets = [
            DashboardWidget(
                id="revenue_overview",
                title="Revenue Overview",
                widget_type="line_chart",
                data_query={"metric": "revenue", "period": "30d"},
                visualization_config={"color": "green", "show_trend": True}
            ),
            DashboardWidget(
                id="traffic_sources",
                title="Traffic Sources",
                widget_type="pie_chart",
                data_query={"metric": "sessions", "group_by": "source"},
                visualization_config={"show_percentages": True}
            ),
            DashboardWidget(
                id="conversion_funnel",
                title="Conversion Funnel",
                widget_type="funnel_chart",
                data_query={"metrics": ["visitors", "leads", "customers"]},
                visualization_config={"show_drop_off": True}
            ),
            DashboardWidget(
                id="social_engagement",
                title="Social Media Engagement",
                widget_type="bar_chart",
                data_query={"metric": "engagement_rate", "group_by": "platform"},
                visualization_config={"horizontal": False}
            )
        ]
        
        self.dashboard_widgets.extend(default_widgets)
        self.logger.info(f"Initialized {len(default_widgets)} default dashboard widgets")
    
    async def collect_metrics(
        self,
        sources: Optional[List[DataSource]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Collect metrics from specified sources.
        
        Args:
            sources: List of data sources to collect from
            start_date: Collection start date
            end_date: Collection end date
            
        Returns:
            Collection results summary
        """
        try:
            if not sources:
                sources = list(DataSource)
            
            if not start_date:
                start_date = datetime.now() - timedelta(hours=1)
            if not end_date:
                end_date = datetime.now()
            
            collection_results = {
                'collected_metrics': 0,
                'sources_processed': 0,
                'errors': []
            }
            
            for source in sources:
                try:
                    metrics = await self._collect_from_source(source, start_date, end_date)
                    self.metrics_data.extend(metrics)
                    collection_results['collected_metrics'] += len(metrics)
                    collection_results['sources_processed'] += 1
                    
                except Exception as e:
                    error_msg = f"Failed to collect from {source.value}: {e}"
                    collection_results['errors'].append(error_msg)
                    self.logger.error(error_msg)
            
            # Clean old data
            await self._cleanup_old_data()
            
            self.logger.info(
                f"Metrics collection completed: {collection_results['collected_metrics']} "
                f"metrics from {collection_results['sources_processed']} sources"
            )
            
            return collection_results
            
        except Exception as e:
            self.logger.error(f"Metrics collection failed: {e}")
            raise IntegrationError(f"Analytics collection failed: {e}")
    
    async def _collect_from_source(
        self,
        source: DataSource,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect metrics from a specific source"""
        
        if source == DataSource.GOOGLE_ANALYTICS:
            return await self._collect_google_analytics(start_date, end_date)
        elif source == DataSource.TIKTOK:
            return await self._collect_tiktok_analytics(start_date, end_date)
        elif source == DataSource.YOUTUBE:
            return await self._collect_youtube_analytics(start_date, end_date)
        elif source == DataSource.EMAIL_MARKETING:
            return await self._collect_email_analytics(start_date, end_date)
        elif source == DataSource.WEBSITE:
            return await self._collect_website_analytics(start_date, end_date)
        elif source == DataSource.SALES:
            return await self._collect_sales_data(start_date, end_date)
        else:
            return []
    
    async def _collect_google_analytics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect Google Analytics data"""
        # Mock implementation - would use actual Google Analytics API
        mock_metrics = [
            MetricData(
                source=DataSource.GOOGLE_ANALYTICS,
                metric_type=MetricType.TRAFFIC,
                name="sessions",
                value=1250,
                timestamp=datetime.now(),
                dimensions={"source": "organic", "medium": "search"}
            ),
            MetricData(
                source=DataSource.GOOGLE_ANALYTICS,
                metric_type=MetricType.TRAFFIC,
                name="pageviews",
                value=3850,
                timestamp=datetime.now(),
                dimensions={"page": "/home"}
            ),
            MetricData(
                source=DataSource.GOOGLE_ANALYTICS,
                metric_type=MetricType.CONVERSION,
                name="conversions",
                value=45,
                timestamp=datetime.now(),
                metadata={"goal_id": "book_purchase"}
            )
        ]
        return mock_metrics
    
    async def _collect_tiktok_analytics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect TikTok analytics data"""
        mock_metrics = [
            MetricData(
                source=DataSource.TIKTOK,
                metric_type=MetricType.SOCIAL,
                name="video_views",
                value=25000,
                timestamp=datetime.now(),
                dimensions={"video_id": "video_123"}
            ),
            MetricData(
                source=DataSource.TIKTOK,
                metric_type=MetricType.ENGAGEMENT,
                name="likes",
                value=1200,
                timestamp=datetime.now(),
                dimensions={"video_id": "video_123"}
            )
        ]
        return mock_metrics
    
    async def _collect_youtube_analytics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect YouTube analytics data"""
        mock_metrics = [
            MetricData(
                source=DataSource.YOUTUBE,
                metric_type=MetricType.SOCIAL,
                name="video_views",
                value=15000,
                timestamp=datetime.now(),
                dimensions={"video_id": "video_456"}
            ),
            MetricData(
                source=DataSource.YOUTUBE,
                metric_type=MetricType.ENGAGEMENT,
                name="watch_time_minutes",
                value=2400,
                timestamp=datetime.now(),
                dimensions={"video_id": "video_456"}
            )
        ]
        return mock_metrics
    
    async def _collect_email_analytics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect email marketing analytics"""
        mock_metrics = [
            MetricData(
                source=DataSource.EMAIL_MARKETING,
                metric_type=MetricType.EMAIL,
                name="emails_sent",
                value=2000,
                timestamp=datetime.now(),
                dimensions={"campaign_id": "camp_123"}
            ),
            MetricData(
                source=DataSource.EMAIL_MARKETING,
                metric_type=MetricType.EMAIL,
                name="open_rate",
                value=0.285,
                timestamp=datetime.now(),
                dimensions={"campaign_id": "camp_123"}
            )
        ]
        return mock_metrics
    
    async def _collect_website_analytics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect website analytics data"""
        mock_metrics = [
            MetricData(
                source=DataSource.WEBSITE,
                metric_type=MetricType.TRAFFIC,
                name="unique_visitors",
                value=800,
                timestamp=datetime.now()
            ),
            MetricData(
                source=DataSource.WEBSITE,
                metric_type=MetricType.ENGAGEMENT,
                name="bounce_rate",
                value=0.45,
                timestamp=datetime.now()
            )
        ]
        return mock_metrics
    
    async def _collect_sales_data(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[MetricData]:
        """Collect sales data"""
        mock_metrics = [
            MetricData(
                source=DataSource.SALES,
                metric_type=MetricType.REVENUE,
                name="revenue",
                value=5420.00,
                timestamp=datetime.now(),
                dimensions={"product": "book_sales"}
            ),
            MetricData(
                source=DataSource.SALES,
                metric_type=MetricType.CONVERSION,
                name="orders",
                value=34,
                timestamp=datetime.now(),
                dimensions={"product": "book_sales"}
            )
        ]
        return mock_metrics
    
    async def _cleanup_old_data(self) -> None:
        """Remove old metric data based on retention policy"""
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)
        
        initial_count = len(self.metrics_data)
        self.metrics_data = [
            metric for metric in self.metrics_data
            if metric.timestamp > cutoff_date
        ]
        
        cleaned_count = initial_count - len(self.metrics_data)
        if cleaned_count > 0:
            self.logger.info(f"Cleaned up {cleaned_count} old metrics")
    
    async def generate_dashboard_data(
        self,
        widget_ids: Optional[List[str]] = None,
        date_range: Optional[Tuple[datetime, datetime]] = None
    ) -> Dict[str, Any]:
        """
        Generate dashboard data for specified widgets.
        
        Args:
            widget_ids: List of widget IDs to generate data for
            date_range: Date range for data filtering
            
        Returns:
            Dashboard data organized by widget
        """
        try:
            if not widget_ids:
                widget_ids = [widget.id for widget in self.dashboard_widgets]
            
            if not date_range:
                end_date = datetime.now()
                start_date = end_date - timedelta(days=30)
                date_range = (start_date, end_date)
            
            dashboard_data = {
                'generated_at': datetime.now().isoformat(),
                'date_range': {
                    'start': date_range[0].isoformat(),
                    'end': date_range[1].isoformat()
                },
                'widgets': {}
            }
            
            for widget_id in widget_ids:
                widget = next(
                    (w for w in self.dashboard_widgets if w.id == widget_id),
                    None
                )
                
                if widget:
                    widget_data = await self._generate_widget_data(widget, date_range)
                    dashboard_data['widgets'][widget_id] = widget_data
            
            # Add summary metrics
            dashboard_data['summary'] = await self._generate_summary_metrics(date_range)
            
            # Check for active alerts
            dashboard_data['alerts'] = await self._check_active_alerts()
            
            self.logger.info(f"Dashboard data generated for {len(widget_ids)} widgets")
            return dashboard_data
            
        except Exception as e:
            self.logger.error(f"Dashboard generation failed: {e}")
            raise IntegrationError(f"Analytics dashboard generation failed: {e}")
    
    async def _generate_widget_data(
        self,
        widget: DashboardWidget,
        date_range: Tuple[datetime, datetime]
    ) -> Dict[str, Any]:
        """Generate data for a specific widget"""
        
        query = widget.data_query
        widget_data = {
            'id': widget.id,
            'title': widget.title,
            'type': widget.widget_type,
            'data': [],
            'config': widget.visualization_config
        }
        
        # Filter metrics based on query
        filtered_metrics = [
            metric for metric in self.metrics_data
            if date_range[0] <= metric.timestamp <= date_range[1]
        ]
        
        if 'metric' in query:
            metric_name = query['metric']
            relevant_metrics = [
                m for m in filtered_metrics
                if m.name == metric_name
            ]
            
            if widget.widget_type == "line_chart":
                # Group by time periods
                widget_data['data'] = self._group_metrics_by_time(relevant_metrics)
            elif widget.widget_type == "pie_chart":
                # Group by dimension
                group_by = query.get('group_by', 'source')
                widget_data['data'] = self._group_metrics_by_dimension(
                    relevant_metrics, group_by
                )
            elif widget.widget_type == "kpi":
                # Single value
                if relevant_metrics:
                    widget_data['data'] = {
                        'value': sum(m.value for m in relevant_metrics),
                        'change': self._calculate_period_change(relevant_metrics)
                    }
        
        return widget_data
    
    def _group_metrics_by_time(self, metrics: List[MetricData]) -> List[Dict[str, Any]]:
        """Group metrics by time periods"""
        # Simplified daily grouping
        daily_data = {}
        
        for metric in metrics:
            date_key = metric.timestamp.strftime('%Y-%m-%d')
            if date_key not in daily_data:
                daily_data[date_key] = 0
            daily_data[date_key] += metric.value
        
        return [
            {'date': date, 'value': value}
            for date, value in sorted(daily_data.items())
        ]
    
    def _group_metrics_by_dimension(
        self,
        metrics: List[MetricData],
        dimension: str
    ) -> List[Dict[str, Any]]:
        """Group metrics by dimension"""
        grouped_data = {}
        
        for metric in metrics:
            if dimension == 'source':
                key = metric.source.value
            elif dimension in metric.dimensions:
                key = metric.dimensions[dimension]
            else:
                key = 'unknown'
            
            if key not in grouped_data:
                grouped_data[key] = 0
            grouped_data[key] += metric.value
        
        return [
            {'label': label, 'value': value}
            for label, value in grouped_data.items()
        ]
    
    def _calculate_period_change(self, metrics: List[MetricData]) -> float:
        """Calculate period-over-period change"""
        if len(metrics) < 2:
            return 0.0
        
        # Simple comparison of first and last values
        metrics.sort(key=lambda x: x.timestamp)
        first_value = metrics[0].value
        last_value = metrics[-1].value
        
        if first_value == 0:
            return 100.0 if last_value > 0 else 0.0
        
        return ((last_value - first_value) / first_value) * 100
    
    async def _generate_summary_metrics(
        self,
        date_range: Tuple[datetime, datetime]
    ) -> Dict[str, Any]:
        """Generate high-level summary metrics"""
        
        # Filter metrics for date range
        filtered_metrics = [
            metric for metric in self.metrics_data
            if date_range[0] <= metric.timestamp <= date_range[1]
        ]
        
        # Calculate summary by metric type
        summary = {}
        
        for metric_type in MetricType:
            type_metrics = [
                m for m in filtered_metrics
                if m.metric_type == metric_type
            ]
            
            if type_metrics:
                summary[metric_type.value] = {
                    'total_value': sum(m.value for m in type_metrics),
                    'metric_count': len(type_metrics),
                    'avg_value': statistics.mean([m.value for m in type_metrics])
                }
        
        return summary
    
    async def _check_active_alerts(self) -> List[Dict[str, Any]]:
        """Check for triggered alerts"""
        triggered_alerts = []
        
        for alert in self.active_alerts:
            if not alert.is_active:
                continue
            
            # Get recent data for alert metric
            recent_metrics = [
                m for m in self.metrics_data
                if (m.name == alert.metric and 
                    m.timestamp > datetime.now() - timedelta(hours=1))
            ]
            
            if not recent_metrics:
                continue
            
            # Calculate current value
            current_value = statistics.mean([m.value for m in recent_metrics])
            
            # Check alert condition
            triggered = False
            if alert.comparison == "gt" and current_value > alert.threshold:
                triggered = True
            elif alert.comparison == "lt" and current_value < alert.threshold:
                triggered = True
            elif alert.comparison == "eq" and abs(current_value - alert.threshold) < 0.01:
                triggered = True
            
            if triggered:
                triggered_alerts.append({
                    'id': alert.id,
                    'name': alert.name,
                    'current_value': current_value,
                    'threshold': alert.threshold,
                    'severity': 'high' if abs(current_value - alert.threshold) > alert.threshold * 0.2 else 'medium',
                    'triggered_at': datetime.now().isoformat()
                })
                
                alert.last_triggered = datetime.now()
        
        return triggered_alerts
    
    async def create_custom_report(
        self,
        report_config: Dict[str, Any],
        output_format: str = "json"
    ) -> Dict[str, Any]:
        """
        Create a custom analytics report.
        
        Args:
            report_config: Report configuration and queries
            output_format: Output format (json, csv, pdf)
            
        Returns:
            Custom report data
        """
        try:
            report_id = f"report_{int(datetime.now().timestamp())}"
            
            # Parse report configuration
            date_range = self._parse_date_range(report_config.get('date_range'))
            metrics = report_config.get('metrics', [])
            dimensions = report_config.get('dimensions', [])
            filters = report_config.get('filters', {})
            
            # Filter and aggregate data
            filtered_data = await self._filter_metrics(filters, date_range)
            aggregated_data = await self._aggregate_metrics(
                filtered_data, metrics, dimensions
            )
            
            # Generate report
            report = {
                'id': report_id,
                'generated_at': datetime.now().isoformat(),
                'config': report_config,
                'date_range': {
                    'start': date_range[0].isoformat(),
                    'end': date_range[1].isoformat()
                },
                'data': aggregated_data,
                'summary': self._generate_report_summary(aggregated_data),
                'format': output_format
            }
            
            self.logger.info(f"Custom report generated: {report_id}")
            return report
            
        except Exception as e:
            self.logger.error(f"Custom report generation failed: {e}")
            raise IntegrationError(f"Custom report generation failed: {e}")
    
    def _parse_date_range(self, date_range_config: Optional[Dict[str, str]]) -> Tuple[datetime, datetime]:
        """Parse date range configuration"""
        if not date_range_config:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            return (start_date, end_date)
        
        start_date = datetime.fromisoformat(date_range_config['start'])
        end_date = datetime.fromisoformat(date_range_config['end'])
        return (start_date, end_date)
    
    async def _filter_metrics(
        self,
        filters: Dict[str, Any],
        date_range: Tuple[datetime, datetime]
    ) -> List[MetricData]:
        """Filter metrics based on criteria"""
        filtered = [
            metric for metric in self.metrics_data
            if date_range[0] <= metric.timestamp <= date_range[1]
        ]
        
        # Apply additional filters
        for filter_key, filter_value in filters.items():
            if filter_key == 'source':
                filtered = [
                    m for m in filtered
                    if m.source.value == filter_value
                ]
            elif filter_key == 'metric_type':
                filtered = [
                    m for m in filtered
                    if m.metric_type.value == filter_value
                ]
        
        return filtered
    
    async def _aggregate_metrics(
        self,
        metrics: List[MetricData],
        metric_names: List[str],
        dimensions: List[str]
    ) -> Dict[str, Any]:
        """Aggregate metrics by specified dimensions"""
        
        aggregated = {
            'metrics': {},
            'dimensions': {},
            'totals': {}
        }
        
        # Aggregate by metric names
        for metric_name in metric_names:
            relevant_metrics = [m for m in metrics if m.name == metric_name]
            if relevant_metrics:
                aggregated['metrics'][metric_name] = {
                    'total': sum(m.value for m in relevant_metrics),
                    'average': statistics.mean([m.value for m in relevant_metrics]),
                    'count': len(relevant_metrics)
                }
        
        # Aggregate by dimensions
        for dimension in dimensions:
            dimension_data = {}
            for metric in metrics:
                if dimension == 'source':
                    key = metric.source.value
                elif dimension in metric.dimensions:
                    key = metric.dimensions[dimension]
                else:
                    continue
                
                if key not in dimension_data:
                    dimension_data[key] = []
                dimension_data[key].append(metric.value)
            
            # Calculate aggregates for each dimension value
            for key, values in dimension_data.items():
                aggregated['dimensions'][f"{dimension}_{key}"] = {
                    'total': sum(values),
                    'average': statistics.mean(values),
                    'count': len(values)
                }
        
        return aggregated
    
    def _generate_report_summary(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary statistics for report"""
        
        summary = {
            'total_metrics': len(data.get('metrics', {})),
            'total_dimensions': len(data.get('dimensions', {})),
            'key_insights': []
        }
        
        # Add basic insights
        metrics_data = data.get('metrics', {})
        if 'revenue' in metrics_data:
            revenue_total = metrics_data['revenue']['total']
            summary['key_insights'].append(
                f"Total revenue: ${revenue_total:,.2f}"
            )
        
        if 'conversions' in metrics_data:
            conversion_total = metrics_data['conversions']['total']
            summary['key_insights'].append(
                f"Total conversions: {conversion_total:,}"
            )
        
        return summary
    
    async def predict_performance(
        self,
        metric_name: str,
        forecast_days: int = 30,
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        """
        Generate performance predictions using historical data.
        
        Args:
            metric_name: Metric to predict
            forecast_days: Number of days to forecast
            confidence_level: Prediction confidence level
            
        Returns:
            Prediction results with confidence intervals
        """
        try:
            # Get historical data for metric
            historical_metrics = [
                m for m in self.metrics_data
                if m.name == metric_name
            ]
            
            if len(historical_metrics) < 7:
                raise ValidationError(f"Insufficient data for prediction: {len(historical_metrics)} points")
            
            # Prepare time series data
            historical_metrics.sort(key=lambda x: x.timestamp)
            values = [m.value for m in historical_metrics]
            dates = [m.timestamp for m in historical_metrics]
            
            # Simple linear trend analysis
            x = np.arange(len(values))
            y = np.array(values)
            
            # Calculate trend
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            
            # Generate predictions
            predictions = []
            last_index = len(values) - 1
            
            for i in range(1, forecast_days + 1):
                predicted_value = intercept + slope * (last_index + i)
                prediction_date = dates[-1] + timedelta(days=i)
                
                # Calculate confidence interval (simplified)
                margin_of_error = std_err * 1.96  # 95% confidence
                
                predictions.append({
                    'date': prediction_date.strftime('%Y-%m-%d'),
                    'predicted_value': max(0, predicted_value),  # Ensure non-negative
                    'lower_bound': max(0, predicted_value - margin_of_error),
                    'upper_bound': predicted_value + margin_of_error,
                    'confidence': confidence_level
                })
            
            # Calculate prediction quality metrics
            prediction_quality = {
                'r_squared': r_value ** 2,
                'trend_direction': 'increasing' if slope > 0 else 'decreasing',
                'trend_strength': abs(slope),
                'data_points_used': len(values),
                'prediction_accuracy': 'high' if r_value ** 2 > 0.7 else 'medium' if r_value ** 2 > 0.4 else 'low'
            }
            
            result = {
                'metric_name': metric_name,
                'forecast_period': f"{forecast_days} days",
                'predictions': predictions,
                'quality': prediction_quality,
                'generated_at': datetime.now().isoformat()
            }
            
            self.logger.info(f"Performance prediction generated for {metric_name}")
            return result
            
        except Exception as e:
            self.logger.error(f"Performance prediction failed: {e}")
            raise IntegrationError(f"Analytics prediction failed: {e}")
    
    async def calculate_attribution(
        self,
        conversion_metric: str = "conversions",
        attribution_window_days: int = 30
    ) -> Dict[str, Any]:
        """
        Calculate attribution across different marketing channels.
        
        Args:
            conversion_metric: Conversion metric to attribute
            attribution_window_days: Attribution window in days
            
        Returns:
            Attribution analysis results
        """
        try:
            # Get conversion events
            cutoff_date = datetime.now() - timedelta(days=attribution_window_days)
            
            conversion_events = [
                m for m in self.metrics_data
                if (m.name == conversion_metric and 
                    m.timestamp > cutoff_date)
            ]
            
            # Get touch point events (simplified)
            touchpoint_events = [
                m for m in self.metrics_data
                if (m.metric_type in [MetricType.TRAFFIC, MetricType.SOCIAL, MetricType.EMAIL] and
                    m.timestamp > cutoff_date)
            ]
            
            # Calculate attribution (simplified first-touch model)
            attribution_data = {}
            
            for source in DataSource:
                source_touchpoints = [
                    t for t in touchpoint_events
                    if t.source == source
                ]
                
                source_conversions = [
                    c for c in conversion_events
                    if c.source == source
                ]
                
                if source_touchpoints:
                    attribution_data[source.value] = {
                        'touchpoints': len(source_touchpoints),
                        'conversions': len(source_conversions),
                        'attribution_percentage': (len(source_conversions) / len(conversion_events) * 100) if conversion_events else 0,
                        'conversion_rate': (len(source_conversions) / len(source_touchpoints) * 100) if source_touchpoints else 0
                    }
            
            # Calculate ROI by channel (if revenue data available)
            for source_name, data in attribution_data.items():
                revenue_metrics = [
                    m for m in self.metrics_data
                    if (m.name == "revenue" and 
                        m.source.value == source_name and
                        m.timestamp > cutoff_date)
                ]
                
                if revenue_metrics:
                    total_revenue = sum(m.value for m in revenue_metrics)
                    data['attributed_revenue'] = total_revenue
                    
                    # Simplified cost calculation (would use actual ad spend data)
                    estimated_cost = total_revenue * 0.3  # Assume 30% cost ratio
                    data['estimated_cost'] = estimated_cost
                    data['roi'] = ((total_revenue - estimated_cost) / estimated_cost * 100) if estimated_cost > 0 else 0
            
            result = {
                'attribution_model': 'first_touch',
                'attribution_window_days': attribution_window_days,
                'total_conversions': len(conversion_events),
                'channels': attribution_data,
                'insights': self._generate_attribution_insights(attribution_data),
                'generated_at': datetime.now().isoformat()
            }
            
            self.logger.info("Attribution analysis completed")
            return result
            
        except Exception as e:
            self.logger.error(f"Attribution calculation failed: {e}")
            raise IntegrationError(f"Attribution analysis failed: {e}")
    
    def _generate_attribution_insights(self, attribution_data: Dict[str, Any]) -> List[str]:
        """Generate insights from attribution analysis"""
        insights = []
        
        if not attribution_data:
            return ["Insufficient data for attribution analysis"]
        
        # Find top performing channel
        top_channel = max(
            attribution_data.items(),
            key=lambda x: x[1].get('attribution_percentage', 0)
        )
        
        insights.append(
            f"{top_channel[0]} drives {top_channel[1]['attribution_percentage']:.1f}% of conversions"
        )
        
        # Find highest converting channel
        highest_conversion_rate = max(
            attribution_data.items(),
            key=lambda x: x[1].get('conversion_rate', 0)
        )
        
        insights.append(
            f"{highest_conversion_rate[0]} has the highest conversion rate at {highest_conversion_rate[1]['conversion_rate']:.1f}%"
        )
        
        # ROI insights
        roi_channels = [
            (channel, data) for channel, data in attribution_data.items()
            if 'roi' in data
        ]
        
        if roi_channels:
            best_roi_channel = max(roi_channels, key=lambda x: x[1]['roi'])
            insights.append(
                f"{best_roi_channel[0]} delivers the highest ROI at {best_roi_channel[1]['roi']:.1f}%"
            )
        
        return insights