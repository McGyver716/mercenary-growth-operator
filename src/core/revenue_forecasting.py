"""
Revenue Forecasting - Advanced predictive models for revenue forecasting and scenario analysis.

This module implements sophisticated forecasting algorithms including time series analysis,
machine learning models, Monte Carlo simulations, and comprehensive scenario planning
for strategic revenue planning and optimization.
"""

import asyncio
import logging
import math
import numpy as np
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
import json
from collections import defaultdict, deque

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, OptimizationError


class ForecastModel(Enum):
    LINEAR_REGRESSION = "linear_regression"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    ARIMA = "arima"
    SEASONAL_DECOMPOSITION = "seasonal_decomposition"
    MONTE_CARLO = "monte_carlo"
    ENSEMBLE = "ensemble"


class ScenarioType(Enum):
    OPTIMISTIC = "optimistic"
    REALISTIC = "realistic"
    PESSIMISTIC = "pessimistic"
    CUSTOM = "custom"


class SeasonalityType(Enum):
    NONE = "none"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"


@dataclass
class DataPoint:
    """Individual data point for forecasting"""
    timestamp: datetime
    value: float
    category: str = "revenue"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ForecastResult:
    """Individual forecast point with confidence intervals"""
    timestamp: datetime
    predicted_value: float
    lower_bound: float
    upper_bound: float
    confidence_level: float = 0.95
    model_used: str = ""
    
    @property
    def confidence_interval_width(self) -> float:
        return self.upper_bound - self.lower_bound
    
    @property
    def margin_of_error(self) -> float:
        return self.confidence_interval_width / 2


@dataclass
class Forecast:
    """Complete forecast with metadata"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    model_type: ForecastModel = ForecastModel.LINEAR_REGRESSION
    
    # Forecast data
    predictions: List[ForecastResult] = field(default_factory=list)
    historical_data: List[DataPoint] = field(default_factory=list)
    
    # Model performance
    accuracy_metrics: Dict[str, float] = field(default_factory=dict)
    validation_score: float = 0.0
    
    # Configuration
    forecast_horizon_days: int = 30
    confidence_level: float = 0.95
    seasonality: SeasonalityType = SeasonalityType.NONE
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    @property
    def total_predicted_revenue(self) -> float:
        return sum(p.predicted_value for p in self.predictions)
    
    @property
    def average_daily_prediction(self) -> float:
        return self.total_predicted_revenue / len(self.predictions) if self.predictions else 0
    
    @property
    def prediction_variance(self) -> float:
        values = [p.predicted_value for p in self.predictions]
        return statistics.variance(values) if len(values) > 1 else 0


@dataclass
class Scenario:
    """Revenue scenario with assumptions and projections"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    scenario_type: ScenarioType = ScenarioType.REALISTIC
    
    # Scenario assumptions
    growth_assumptions: Dict[str, float] = field(default_factory=dict)
    market_conditions: Dict[str, Any] = field(default_factory=dict)
    business_factors: Dict[str, Any] = field(default_factory=dict)
    
    # Scenario results
    forecast: Optional[Forecast] = None
    probability: float = 0.33  # Equal probability by default
    impact_analysis: Dict[str, Any] = field(default_factory=dict)
    
    # Risk assessment
    risk_factors: List[str] = field(default_factory=list)
    mitigation_strategies: List[str] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.now)


class TimeSeriesAnalyzer:
    """Time series analysis for revenue forecasting"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.TimeSeriesAnalyzer")
    
    def detect_seasonality(self, data: List[DataPoint]) -> Dict[str, Any]:
        """Detect seasonal patterns in the data"""
        
        if len(data) < 14:  # Need at least 2 weeks of data
            return {'seasonality_type': SeasonalityType.NONE, 'strength': 0.0}
        
        # Extract daily values
        daily_values = defaultdict(list)
        for point in data:
            day_of_week = point.timestamp.weekday()
            daily_values[day_of_week].append(point.value)
        
        # Calculate average for each day of week
        daily_averages = {day: statistics.mean(values) for day, values in daily_values.items() if values}
        
        if len(daily_averages) < 7:
            return {'seasonality_type': SeasonalityType.NONE, 'strength': 0.0}
        
        # Calculate coefficient of variation to measure seasonality strength
        avg_values = list(daily_averages.values())
        overall_mean = statistics.mean(avg_values)
        std_dev = statistics.stdev(avg_values) if len(avg_values) > 1 else 0
        
        seasonality_strength = std_dev / overall_mean if overall_mean > 0 else 0
        
        # Determine seasonality type based on data length and patterns
        data_span_days = (max(p.timestamp for p in data) - min(p.timestamp for p in data)).days
        
        if seasonality_strength > 0.2:  # Significant variation
            if data_span_days > 365:
                seasonality_type = SeasonalityType.ANNUAL
            elif data_span_days > 90:
                seasonality_type = SeasonalityType.QUARTERLY
            elif data_span_days > 30:
                seasonality_type = SeasonalityType.MONTHLY
            else:
                seasonality_type = SeasonalityType.WEEKLY
        else:
            seasonality_type = SeasonalityType.NONE
        
        return {
            'seasonality_type': seasonality_type,
            'strength': seasonality_strength,
            'daily_patterns': daily_averages
        }
    
    def detect_trend(self, data: List[DataPoint]) -> Dict[str, Any]:
        """Detect trend in the data"""
        
        if len(data) < 3:
            return {'trend': 'none', 'slope': 0.0, 'strength': 0.0}
        
        # Simple linear regression to detect trend
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        
        # Convert timestamps to days from start
        start_time = sorted_data[0].timestamp
        x_values = [(point.timestamp - start_time).days for point in sorted_data]
        y_values = [point.value for point in sorted_data]
        
        # Calculate linear regression
        n = len(x_values)
        x_mean = statistics.mean(x_values)
        y_mean = statistics.mean(y_values)
        
        numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
        denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            slope = 0
        else:
            slope = numerator / denominator
        
        # Calculate R-squared for trend strength
        y_pred = [y_mean + slope * (x - x_mean) for x in x_values]
        ss_res = sum((y_values[i] - y_pred[i]) ** 2 for i in range(n))
        ss_tot = sum((y - y_mean) ** 2 for y in y_values)
        
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        # Determine trend direction
        if abs(slope) < 0.01:
            trend = 'none'
        elif slope > 0:
            trend = 'increasing'
        else:
            trend = 'decreasing'
        
        return {
            'trend': trend,
            'slope': slope,
            'strength': r_squared,
            'daily_change': slope
        }
    
    def calculate_moving_average(self, data: List[DataPoint], window: int = 7) -> List[float]:
        """Calculate moving average for smoothing"""
        
        if len(data) < window:
            return [point.value for point in data]
        
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        values = [point.value for point in sorted_data]
        
        moving_averages = []
        for i in range(len(values)):
            if i < window - 1:
                # For early values, use available data
                avg = statistics.mean(values[:i+1])
            else:
                # Use full window
                avg = statistics.mean(values[i-window+1:i+1])
            moving_averages.append(avg)
        
        return moving_averages


class LinearRegressionForecaster:
    """Linear regression forecasting model"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.LinearRegressionForecaster")
        self.slope = 0.0
        self.intercept = 0.0
        self.r_squared = 0.0
    
    def fit(self, data: List[DataPoint]) -> Dict[str, Any]:
        """Fit linear regression model"""
        
        if len(data) < 2:
            raise ValueError("Need at least 2 data points for linear regression")
        
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        
        # Convert to numerical format
        start_time = sorted_data[0].timestamp
        x_values = [(point.timestamp - start_time).days for point in sorted_data]
        y_values = [point.value for point in sorted_data]
        
        # Calculate regression coefficients
        n = len(x_values)
        x_mean = statistics.mean(x_values)
        y_mean = statistics.mean(y_values)
        
        numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
        denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            self.slope = 0
            self.intercept = y_mean
        else:
            self.slope = numerator / denominator
            self.intercept = y_mean - self.slope * x_mean
        
        # Calculate R-squared
        y_pred = [self.intercept + self.slope * x for x in x_values]
        ss_res = sum((y_values[i] - y_pred[i]) ** 2 for i in range(n))
        ss_tot = sum((y - y_mean) ** 2 for y in y_values)
        
        self.r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        return {
            'slope': self.slope,
            'intercept': self.intercept,
            'r_squared': self.r_squared
        }
    
    def predict(self, 
               start_date: datetime, 
               days: int, 
               confidence_level: float = 0.95) -> List[ForecastResult]:
        """Generate predictions"""
        
        predictions = []
        
        for i in range(days):
            prediction_date = start_date + timedelta(days=i)
            days_from_start = i
            
            predicted_value = self.intercept + self.slope * days_from_start
            
            # Simple confidence interval based on R-squared
            error_factor = (1 - self.r_squared) * predicted_value * 0.5
            margin = error_factor * (2.0 if confidence_level >= 0.95 else 1.5)
            
            lower_bound = max(0, predicted_value - margin)
            upper_bound = predicted_value + margin
            
            forecast_point = ForecastResult(
                timestamp=prediction_date,
                predicted_value=max(0, predicted_value),
                lower_bound=lower_bound,
                upper_bound=upper_bound,
                confidence_level=confidence_level,
                model_used="linear_regression"
            )
            
            predictions.append(forecast_point)
        
        return predictions


class ExponentialSmoothingForecaster:
    """Exponential smoothing forecasting model"""
    
    def __init__(self, alpha: float = 0.3):
        self.alpha = alpha  # Smoothing parameter
        self.logger = get_logger(f"{__name__}.ExponentialSmoothingForecaster")
        self.last_smoothed_value = 0.0
        self.trend = 0.0
    
    def fit(self, data: List[DataPoint]) -> Dict[str, Any]:
        """Fit exponential smoothing model"""
        
        if len(data) < 2:
            raise ValueError("Need at least 2 data points for exponential smoothing")
        
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        values = [point.value for point in sorted_data]
        
        # Simple exponential smoothing
        smoothed_values = [values[0]]  # Start with first value
        
        for i in range(1, len(values)):
            smoothed = self.alpha * values[i] + (1 - self.alpha) * smoothed_values[i-1]
            smoothed_values.append(smoothed)
        
        self.last_smoothed_value = smoothed_values[-1]
        
        # Estimate trend from last few points
        if len(smoothed_values) >= 3:
            recent_values = smoothed_values[-3:]
            self.trend = (recent_values[-1] - recent_values[0]) / len(recent_values)
        else:
            self.trend = 0
        
        # Calculate accuracy
        errors = [abs(values[i] - smoothed_values[i]) for i in range(len(values))]
        mae = statistics.mean(errors)
        mape = statistics.mean([errors[i] / max(0.1, values[i]) for i in range(len(values))]) * 100
        
        return {
            'alpha': self.alpha,
            'last_smoothed_value': self.last_smoothed_value,
            'trend': self.trend,
            'mae': mae,
            'mape': mape
        }
    
    def predict(self, 
               start_date: datetime, 
               days: int, 
               confidence_level: float = 0.95) -> List[ForecastResult]:
        """Generate predictions with trend"""
        
        predictions = []
        current_value = self.last_smoothed_value
        
        for i in range(days):
            prediction_date = start_date + timedelta(days=i)
            
            # Apply trend
            predicted_value = current_value + (self.trend * i)
            predicted_value = max(0, predicted_value)
            
            # Confidence interval widens with time
            time_factor = 1 + (i / 30)  # Wider interval for longer horizons
            base_error = predicted_value * 0.2  # 20% base error
            margin = base_error * time_factor
            
            lower_bound = max(0, predicted_value - margin)
            upper_bound = predicted_value + margin
            
            forecast_point = ForecastResult(
                timestamp=prediction_date,
                predicted_value=predicted_value,
                lower_bound=lower_bound,
                upper_bound=upper_bound,
                confidence_level=confidence_level,
                model_used="exponential_smoothing"
            )
            
            predictions.append(forecast_point)
        
        return predictions


class MonteCarloForecaster:
    """Monte Carlo simulation for revenue forecasting"""
    
    def __init__(self, num_simulations: int = 1000):
        self.num_simulations = num_simulations
        self.logger = get_logger(f"{__name__}.MonteCarloForecaster")
        self.historical_stats = {}
    
    def fit(self, data: List[DataPoint]) -> Dict[str, Any]:
        """Analyze historical data for Monte Carlo parameters"""
        
        if len(data) < 7:
            raise ValueError("Need at least 7 data points for Monte Carlo simulation")
        
        sorted_data = sorted(data, key=lambda x: x.timestamp)
        values = [point.value for point in sorted_data]
        
        # Calculate daily changes
        daily_changes = []
        for i in range(1, len(values)):
            if values[i-1] > 0:
                change = (values[i] - values[i-1]) / values[i-1]
                daily_changes.append(change)
        
        # Statistical parameters
        mean_change = statistics.mean(daily_changes) if daily_changes else 0
        std_change = statistics.stdev(daily_changes) if len(daily_changes) > 1 else 0.1
        
        self.historical_stats = {
            'mean_daily_change': mean_change,
            'std_daily_change': std_change,
            'last_value': values[-1],
            'min_value': min(values),
            'max_value': max(values),
            'volatility': std_change
        }
        
        return self.historical_stats
    
    def predict(self, 
               start_date: datetime, 
               days: int, 
               confidence_level: float = 0.95) -> List[ForecastResult]:
        """Generate Monte Carlo predictions"""
        
        predictions = []
        last_value = self.historical_stats['last_value']
        mean_change = self.historical_stats['mean_daily_change']
        std_change = self.historical_stats['std_daily_change']
        
        for day in range(days):
            prediction_date = start_date + timedelta(days=day)
            
            # Run Monte Carlo simulations
            simulated_values = []
            
            for _ in range(self.num_simulations):
                current_value = last_value
                
                # Simulate path to this day
                for _ in range(day + 1):
                    # Random daily change
                    daily_change = random.gauss(mean_change, std_change)
                    current_value = max(0, current_value * (1 + daily_change))
                
                simulated_values.append(current_value)
            
            # Calculate statistics from simulations
            simulated_values.sort()
            
            predicted_value = statistics.mean(simulated_values)
            
            # Confidence intervals
            alpha = 1 - confidence_level
            lower_percentile = alpha / 2
            upper_percentile = 1 - (alpha / 2)
            
            lower_bound = np.percentile(simulated_values, lower_percentile * 100)
            upper_bound = np.percentile(simulated_values, upper_percentile * 100)
            
            forecast_point = ForecastResult(
                timestamp=prediction_date,
                predicted_value=predicted_value,
                lower_bound=lower_bound,
                upper_bound=upper_bound,
                confidence_level=confidence_level,
                model_used="monte_carlo"
            )
            
            predictions.append(forecast_point)
        
        return predictions


class RevenueForecaster:
    """
    Advanced Revenue Forecasting System
    
    Combines multiple forecasting models and scenario analysis to provide
    comprehensive revenue predictions with confidence intervals and risk assessment.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Forecasting models
        self.models = {
            ForecastModel.LINEAR_REGRESSION: LinearRegressionForecaster(),
            ForecastModel.EXPONENTIAL_SMOOTHING: ExponentialSmoothingForecaster(),
            ForecastModel.MONTE_CARLO: MonteCarloForecaster()
        }
        
        # Time series analyzer
        self.ts_analyzer = TimeSeriesAnalyzer()
        
        # Data storage
        self.forecasts: Dict[str, Forecast] = {}
        self.scenarios: Dict[str, Scenario] = {}
        self.historical_data: List[DataPoint] = []
        
        # Configuration
        self.default_forecast_horizon = self.config.get('default_forecast_horizon_days', 30)
        self.default_confidence_level = self.config.get('default_confidence_level', 0.95)
        
        self.logger.info("Revenue Forecaster initialized")
    
    def add_historical_data(self, data_points: List[DataPoint]) -> None:
        """Add historical data for forecasting"""
        self.historical_data.extend(data_points)
        # Sort by timestamp to maintain chronological order
        self.historical_data.sort(key=lambda x: x.timestamp)
        
        self.logger.info(f"Added {len(data_points)} historical data points")
    
    def create_forecast(self,
                       name: str,
                       model_type: ForecastModel = ForecastModel.LINEAR_REGRESSION,
                       horizon_days: int = None,
                       confidence_level: float = None,
                       data_points: List[DataPoint] = None) -> str:
        """Create a new revenue forecast"""
        
        horizon_days = horizon_days or self.default_forecast_horizon
        confidence_level = confidence_level or self.default_confidence_level
        data_points = data_points or self.historical_data
        
        if not data_points:
            raise RevenueError("No historical data available for forecasting")
        
        # Analyze data characteristics
        seasonality_info = self.ts_analyzer.detect_seasonality(data_points)
        trend_info = self.ts_analyzer.detect_trend(data_points)
        
        # Get the appropriate model
        model = self.models.get(model_type)
        if not model:
            raise RevenueError(f"Unknown model type: {model_type}")
        
        # Fit the model
        try:
            model_params = model.fit(data_points)
        except Exception as e:
            self.logger.error(f"Failed to fit model {model_type}: {e}")
            raise RevenueError(f"Model fitting failed: {e}")
        
        # Generate predictions
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        predictions = model.predict(start_date, horizon_days, confidence_level)
        
        # Calculate accuracy metrics using cross-validation
        accuracy_metrics = self._calculate_model_accuracy(model, data_points)
        
        # Create forecast
        forecast = Forecast(
            name=name,
            model_type=model_type,
            predictions=predictions,
            historical_data=data_points.copy(),
            accuracy_metrics=accuracy_metrics,
            validation_score=accuracy_metrics.get('mape', 100) / 100,  # Convert MAPE to 0-1 scale
            forecast_horizon_days=horizon_days,
            confidence_level=confidence_level,
            seasonality=seasonality_info['seasonality_type']
        )
        
        self.forecasts[forecast.id] = forecast
        
        self.logger.info(f"Created forecast '{name}' with {len(predictions)} predictions")
        return forecast.id
    
    def create_ensemble_forecast(self,
                               name: str,
                               model_types: List[ForecastModel] = None,
                               horizon_days: int = None,
                               confidence_level: float = None) -> str:
        """Create ensemble forecast combining multiple models"""
        
        model_types = model_types or [ForecastModel.LINEAR_REGRESSION, ForecastModel.EXPONENTIAL_SMOOTHING]
        horizon_days = horizon_days or self.default_forecast_horizon
        confidence_level = confidence_level or self.default_confidence_level
        
        if not self.historical_data:
            raise RevenueError("No historical data available for forecasting")
        
        # Create individual forecasts
        individual_forecasts = []
        model_weights = {}
        
        for model_type in model_types:
            try:
                model = self.models[model_type]
                model_params = model.fit(self.historical_data)
                
                start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                predictions = model.predict(start_date, horizon_days, confidence_level)
                
                # Calculate model weight based on accuracy
                accuracy_metrics = self._calculate_model_accuracy(model, self.historical_data)
                mape = accuracy_metrics.get('mape', 100)
                weight = 1 / (1 + mape / 100)  # Lower MAPE gets higher weight
                
                individual_forecasts.append(predictions)
                model_weights[model_type] = weight
                
            except Exception as e:
                self.logger.warning(f"Failed to include model {model_type} in ensemble: {e}")
        
        if not individual_forecasts:
            raise RevenueError("No models could be fitted for ensemble forecast")
        
        # Normalize weights
        total_weight = sum(model_weights.values())
        model_weights = {k: v / total_weight for k, v in model_weights.items()}
        
        # Combine predictions using weighted average
        ensemble_predictions = []
        
        for i in range(horizon_days):
            timestamp = individual_forecasts[0][i].timestamp
            
            # Weighted average of predictions
            weighted_prediction = sum(
                forecasts[i].predicted_value * model_weights.get(model_types[j], 0)
                for j, forecasts in enumerate(individual_forecasts)
            )
            
            # Conservative approach: use widest confidence intervals
            lower_bounds = [forecasts[i].lower_bound for forecasts in individual_forecasts]
            upper_bounds = [forecasts[i].upper_bound for forecasts in individual_forecasts]
            
            ensemble_point = ForecastResult(
                timestamp=timestamp,
                predicted_value=weighted_prediction,
                lower_bound=min(lower_bounds),
                upper_bound=max(upper_bounds),
                confidence_level=confidence_level,
                model_used="ensemble"
            )
            
            ensemble_predictions.append(ensemble_point)
        
        # Create ensemble forecast
        forecast = Forecast(
            name=name,
            model_type=ForecastModel.ENSEMBLE,
            predictions=ensemble_predictions,
            historical_data=self.historical_data.copy(),
            forecast_horizon_days=horizon_days,
            confidence_level=confidence_level
        )
        
        self.forecasts[forecast.id] = forecast
        
        self.logger.info(f"Created ensemble forecast '{name}' using {len(model_types)} models")
        return forecast.id
    
    def create_scenario_analysis(self,
                               base_forecast_id: str,
                               scenarios: List[Dict[str, Any]]) -> Dict[str, str]:
        """Create multiple scenario forecasts"""
        
        base_forecast = self.forecasts.get(base_forecast_id)
        if not base_forecast:
            raise RevenueError(f"Base forecast {base_forecast_id} not found")
        
        scenario_ids = {}
        
        for scenario_config in scenarios:
            scenario_name = scenario_config['name']
            scenario_type = ScenarioType(scenario_config.get('type', 'custom'))
            growth_assumptions = scenario_config.get('growth_assumptions', {})
            
            # Apply scenario adjustments to base forecast
            adjusted_predictions = []
            
            for i, base_prediction in enumerate(base_forecast.predictions):
                # Apply growth multipliers
                daily_multiplier = 1.0
                
                # Apply different growth patterns
                if 'daily_growth_rate' in growth_assumptions:
                    daily_growth = growth_assumptions['daily_growth_rate']
                    daily_multiplier *= (1 + daily_growth) ** i
                
                if 'market_factor' in growth_assumptions:
                    daily_multiplier *= growth_assumptions['market_factor']
                
                if 'seasonal_adjustment' in growth_assumptions:
                    # Apply seasonal patterns
                    month = base_prediction.timestamp.month
                    seasonal_factors = growth_assumptions['seasonal_adjustment']
                    if str(month) in seasonal_factors:
                        daily_multiplier *= seasonal_factors[str(month)]
                
                # Create adjusted prediction
                adjusted_value = base_prediction.predicted_value * daily_multiplier
                adjusted_lower = base_prediction.lower_bound * daily_multiplier * 0.8  # More conservative
                adjusted_upper = base_prediction.upper_bound * daily_multiplier * 1.2  # More optimistic
                
                adjusted_prediction = ForecastResult(
                    timestamp=base_prediction.timestamp,
                    predicted_value=adjusted_value,
                    lower_bound=adjusted_lower,
                    upper_bound=adjusted_upper,
                    confidence_level=base_prediction.confidence_level,
                    model_used=f"scenario_{scenario_type.value}"
                )
                
                adjusted_predictions.append(adjusted_prediction)
            
            # Create scenario forecast
            scenario_forecast = Forecast(
                name=f"{scenario_name} Scenario",
                model_type=ForecastModel.ENSEMBLE,  # Scenario-based
                predictions=adjusted_predictions,
                historical_data=base_forecast.historical_data,
                forecast_horizon_days=base_forecast.forecast_horizon_days,
                confidence_level=base_forecast.confidence_level
            )
            
            # Create scenario
            scenario = Scenario(
                name=scenario_name,
                scenario_type=scenario_type,
                growth_assumptions=growth_assumptions,
                forecast=scenario_forecast,
                probability=scenario_config.get('probability', 0.33)
            )
            
            self.scenarios[scenario.id] = scenario
            self.forecasts[scenario_forecast.id] = scenario_forecast
            scenario_ids[scenario_name] = scenario.id
        
        self.logger.info(f"Created {len(scenarios)} scenario forecasts")
        return scenario_ids
    
    def get_forecast_summary(self, forecast_id: str) -> Dict[str, Any]:
        """Get comprehensive forecast summary"""
        
        forecast = self.forecasts.get(forecast_id)
        if not forecast:
            raise RevenueError(f"Forecast {forecast_id} not found")
        
        predictions = forecast.predictions
        if not predictions:
            return {'error': 'No predictions available'}
        
        # Calculate summary statistics
        total_predicted = sum(p.predicted_value for p in predictions)
        avg_daily = total_predicted / len(predictions)
        
        # Confidence interval analysis
        avg_lower = sum(p.lower_bound for p in predictions) / len(predictions)
        avg_upper = sum(p.upper_bound for p in predictions) / len(predictions)
        avg_margin = (avg_upper - avg_lower) / 2
        
        # Risk assessment
        downside_risk = (avg_daily - avg_lower) / avg_daily if avg_daily > 0 else 0
        upside_potential = (avg_upper - avg_daily) / avg_daily if avg_daily > 0 else 0
        
        # Trend analysis
        early_avg = statistics.mean([p.predicted_value for p in predictions[:7]]) if len(predictions) >= 7 else avg_daily
        late_avg = statistics.mean([p.predicted_value for p in predictions[-7:]]) if len(predictions) >= 7 else avg_daily
        trend_direction = "increasing" if late_avg > early_avg else "decreasing" if late_avg < early_avg else "stable"
        
        summary = {
            'forecast_id': forecast_id,
            'forecast_name': forecast.name,
            'model_type': forecast.model_type.value,
            'horizon_days': len(predictions),
            'confidence_level': forecast.confidence_level,
            
            'predictions': {
                'total_revenue': total_predicted,
                'average_daily': avg_daily,
                'first_week_avg': early_avg,
                'last_week_avg': late_avg,
                'trend_direction': trend_direction
            },
            
            'confidence_intervals': {
                'average_lower_bound': avg_lower,
                'average_upper_bound': avg_upper,
                'average_margin_of_error': avg_margin,
                'margin_percentage': (avg_margin / avg_daily * 100) if avg_daily > 0 else 0
            },
            
            'risk_assessment': {
                'downside_risk_percentage': downside_risk * 100,
                'upside_potential_percentage': upside_potential * 100,
                'volatility': statistics.stdev([p.predicted_value for p in predictions]) if len(predictions) > 1 else 0
            },
            
            'model_performance': forecast.accuracy_metrics,
            'created_at': forecast.created_at.isoformat()
        }
        
        return summary
    
    def compare_scenarios(self, scenario_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple scenarios"""
        
        scenarios_data = []
        
        for scenario_id in scenario_ids:
            scenario = self.scenarios.get(scenario_id)
            if not scenario or not scenario.forecast:
                continue
            
            forecast = scenario.forecast
            total_revenue = sum(p.predicted_value for p in forecast.predictions)
            avg_daily = total_revenue / len(forecast.predictions) if forecast.predictions else 0
            
            scenarios_data.append({
                'id': scenario_id,
                'name': scenario.name,
                'type': scenario.scenario_type.value,
                'probability': scenario.probability,
                'total_revenue': total_revenue,
                'average_daily': avg_daily,
                'growth_assumptions': scenario.growth_assumptions
            })
        
        if not scenarios_data:
            return {'error': 'No valid scenarios found'}
        
        # Sort by total revenue
        scenarios_data.sort(key=lambda x: x['total_revenue'], reverse=True)
        
        # Calculate expected value (probability-weighted)
        expected_revenue = sum(s['total_revenue'] * s['probability'] for s in scenarios_data)
        expected_daily = sum(s['average_daily'] * s['probability'] for s in scenarios_data)
        
        # Risk metrics
        revenues = [s['total_revenue'] for s in scenarios_data]
        revenue_std = statistics.stdev(revenues) if len(revenues) > 1 else 0
        coefficient_of_variation = revenue_std / expected_revenue if expected_revenue > 0 else 0
        
        comparison = {
            'scenarios': scenarios_data,
            'expected_value': {
                'total_revenue': expected_revenue,
                'average_daily': expected_daily
            },
            'risk_metrics': {
                'revenue_standard_deviation': revenue_std,
                'coefficient_of_variation': coefficient_of_variation,
                'best_case': max(revenues),
                'worst_case': min(revenues),
                'range': max(revenues) - min(revenues)
            },
            'recommendations': self._generate_scenario_recommendations(scenarios_data)
        }
        
        return comparison
    
    def _calculate_model_accuracy(self, model, data: List[DataPoint]) -> Dict[str, float]:
        """Calculate model accuracy using cross-validation"""
        
        if len(data) < 10:
            return {'mape': 50.0, 'mae': 0.0, 'rmse': 0.0}
        
        # Simple time series cross-validation
        split_point = len(data) // 2
        train_data = data[:split_point]
        test_data = data[split_point:]
        
        try:
            # Refit model on training data
            model.fit(train_data)
            
            # Predict test period
            test_start = test_data[0].timestamp
            test_days = len(test_data)
            predictions = model.predict(test_start, test_days)
            
            # Calculate errors
            actual_values = [point.value for point in test_data]
            predicted_values = [pred.predicted_value for pred in predictions[:len(actual_values)]]
            
            errors = [abs(actual_values[i] - predicted_values[i]) for i in range(len(actual_values))]
            squared_errors = [(actual_values[i] - predicted_values[i]) ** 2 for i in range(len(actual_values))]
            
            mae = statistics.mean(errors)
            rmse = math.sqrt(statistics.mean(squared_errors))
            
            # MAPE (Mean Absolute Percentage Error)
            mape_values = [errors[i] / max(0.1, actual_values[i]) * 100 for i in range(len(actual_values))]
            mape = statistics.mean(mape_values)
            
            return {
                'mape': mape,
                'mae': mae,
                'rmse': rmse
            }
            
        except Exception as e:
            self.logger.warning(f"Could not calculate model accuracy: {e}")
            return {'mape': 50.0, 'mae': 0.0, 'rmse': 0.0}
    
    def _generate_scenario_recommendations(self, scenarios_data: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on scenario analysis"""
        
        recommendations = []
        
        if len(scenarios_data) < 2:
            return ["Need at least 2 scenarios for meaningful analysis"]
        
        # Identify best and worst scenarios
        best_scenario = scenarios_data[0]  # Already sorted by revenue
        worst_scenario = scenarios_data[-1]
        
        revenue_range = best_scenario['total_revenue'] - worst_scenario['total_revenue']
        avg_revenue = statistics.mean([s['total_revenue'] for s in scenarios_data])
        
        # Risk tolerance recommendations
        if revenue_range > avg_revenue * 0.5:
            recommendations.append("High revenue variability detected - consider risk mitigation strategies")
            recommendations.append("Diversify revenue streams to reduce scenario dependency")
        
        # Scenario-specific recommendations
        if worst_scenario['total_revenue'] < avg_revenue * 0.7:
            recommendations.append("Worst-case scenario shows significant downside risk")
            recommendations.append("Develop contingency plans for low-revenue scenarios")
        
        if best_scenario['total_revenue'] > avg_revenue * 1.3:
            recommendations.append("Best-case scenario shows high upside potential")
            recommendations.append("Prepare resources to capitalize on optimal conditions")
        
        # Probability-weighted recommendations
        high_prob_scenarios = [s for s in scenarios_data if s['probability'] > 0.4]
        if high_prob_scenarios:
            recommendations.append(f"Focus planning on high-probability scenario: {high_prob_scenarios[0]['name']}")
        
        return recommendations