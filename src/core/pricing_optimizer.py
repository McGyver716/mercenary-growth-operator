"""
Pricing Optimizer - Advanced automated pricing optimization with machine learning.

This module implements dynamic pricing strategies using machine learning algorithms
to maximize revenue through real-time price optimization, demand forecasting,
and competitive analysis.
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
from abc import ABC, abstractmethod

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, OptimizationError


class PricingStrategy(Enum):
    FIXED = "fixed"
    DYNAMIC = "dynamic"
    COMPETITIVE = "competitive"
    VALUE_BASED = "value_based"
    PENETRATION = "penetration"
    PREMIUM = "premium"
    PSYCHOLOGICAL = "psychological"
    BUNDLE = "bundle"
    FREEMIUM = "freemium"


class OptimizationAlgorithm(Enum):
    GRADIENT_ASCENT = "gradient_ascent"
    GENETIC_ALGORITHM = "genetic_algorithm"
    BAYESIAN_OPTIMIZATION = "bayesian_optimization"
    REINFORCEMENT_LEARNING = "reinforcement_learning"
    MULTI_ARMED_BANDIT = "multi_armed_bandit"


class PriceElasticity(Enum):
    HIGHLY_ELASTIC = "highly_elastic"      # > 1.0
    ELASTIC = "elastic"                    # 0.5 - 1.0
    MODERATELY_ELASTIC = "moderately_elastic"  # 0.1 - 0.5
    INELASTIC = "inelastic"               # < 0.1


@dataclass
class PricePoint:
    """Individual price point with performance metrics"""
    price: float = 0.0
    demand: int = 0
    revenue: float = 0.0
    profit: float = 0.0
    conversion_rate: float = 0.0
    customer_acquisition_cost: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def profit_margin(self) -> float:
        return (self.profit / self.revenue * 100) if self.revenue > 0 else 0.0
    
    @property
    def revenue_per_customer(self) -> float:
        return self.revenue / self.demand if self.demand > 0 else 0.0


@dataclass
class DemandCurve:
    """Demand curve analysis for a product/service"""
    product_id: str = ""
    price_points: List[PricePoint] = field(default_factory=list)
    elasticity: Optional[float] = None
    elasticity_category: Optional[PriceElasticity] = None
    optimal_price: Optional[float] = None
    max_revenue_price: Optional[float] = None
    max_profit_price: Optional[float] = None
    
    def calculate_elasticity(self) -> float:
        """Calculate price elasticity of demand"""
        if len(self.price_points) < 2:
            return 0.0
        
        # Sort by price
        sorted_points = sorted(self.price_points, key=lambda p: p.price)
        
        # Calculate elasticity using arc elasticity formula
        elasticities = []
        for i in range(1, len(sorted_points)):
            p1, p2 = sorted_points[i-1], sorted_points[i]
            
            if p1.demand > 0 and p2.demand > 0 and p1.price != p2.price:
                # Arc elasticity: (ΔQ/Q_avg) / (ΔP/P_avg)
                q_change = (p2.demand - p1.demand) / ((p1.demand + p2.demand) / 2)
                p_change = (p2.price - p1.price) / ((p1.price + p2.price) / 2)
                
                if p_change != 0:
                    elasticity = q_change / p_change
                    elasticities.append(abs(elasticity))  # Use absolute value
        
        if elasticities:
            avg_elasticity = statistics.mean(elasticities)
            self.elasticity = avg_elasticity
            
            # Categorize elasticity
            if avg_elasticity > 1.0:
                self.elasticity_category = PriceElasticity.HIGHLY_ELASTIC
            elif avg_elasticity > 0.5:
                self.elasticity_category = PriceElasticity.ELASTIC
            elif avg_elasticity > 0.1:
                self.elasticity_category = PriceElasticity.MODERATELY_ELASTIC
            else:
                self.elasticity_category = PriceElasticity.INELASTIC
            
            return avg_elasticity
        
        return 0.0
    
    def find_optimal_prices(self) -> Dict[str, float]:
        """Find optimal prices for different objectives"""
        if not self.price_points:
            return {}
        
        # Find price that maximizes revenue
        max_revenue_point = max(self.price_points, key=lambda p: p.revenue)
        self.max_revenue_price = max_revenue_point.price
        
        # Find price that maximizes profit
        max_profit_point = max(self.price_points, key=lambda p: p.profit)
        self.max_profit_price = max_profit_point.price
        
        # Find optimal price using marginal analysis
        # For simplicity, use profit-maximizing price as optimal
        self.optimal_price = self.max_profit_price
        
        return {
            'optimal': self.optimal_price,
            'max_revenue': self.max_revenue_price,
            'max_profit': self.max_profit_price
        }


class PricingAlgorithm(ABC):
    """Abstract base class for pricing algorithms"""
    
    @abstractmethod
    async def optimize_price(self, 
                           current_price: float, 
                           historical_data: List[PricePoint],
                           constraints: Dict[str, Any]) -> float:
        """Optimize price based on historical data and constraints"""
        pass


class GradientAscentPricer(PricingAlgorithm):
    """Gradient ascent optimization for pricing"""
    
    def __init__(self, learning_rate: float = 0.01, max_iterations: int = 100):
        self.learning_rate = learning_rate
        self.max_iterations = max_iterations
        self.logger = get_logger(f"{__name__}.GradientAscentPricer")
    
    async def optimize_price(self, 
                           current_price: float, 
                           historical_data: List[PricePoint],
                           constraints: Dict[str, Any]) -> float:
        """Find optimal price using gradient ascent on profit function"""
        
        if len(historical_data) < 3:
            # Not enough data for optimization
            return current_price
        
        min_price = constraints.get('min_price', current_price * 0.5)
        max_price = constraints.get('max_price', current_price * 2.0)
        
        # Fit a simple demand function: demand = a - b * price
        prices = [p.price for p in historical_data]
        demands = [p.demand for p in historical_data]
        
        if len(set(prices)) < 2:
            return current_price
        
        # Linear regression to find demand function coefficients
        a, b = self._fit_linear_demand(prices, demands)
        
        if b <= 0:  # Invalid demand function
            return current_price
        
        # Cost per unit (simplified)
        cost_per_unit = constraints.get('cost_per_unit', current_price * 0.3)
        
        # Optimize profit = (price - cost) * demand = (price - cost) * (a - b * price)
        # d(profit)/d(price) = a - 2*b*price + b*cost
        # Set to 0: optimal_price = (a + b*cost) / (2*b)
        
        optimal_price = (a + b * cost_per_unit) / (2 * b)
        
        # Apply constraints
        optimal_price = max(min_price, min(max_price, optimal_price))
        
        self.logger.info(f"Gradient ascent optimization: {current_price:.2f} -> {optimal_price:.2f}")
        return optimal_price
    
    def _fit_linear_demand(self, prices: List[float], demands: List[int]) -> Tuple[float, float]:
        """Fit linear demand function using least squares"""
        n = len(prices)
        if n < 2:
            return 0.0, 0.0
        
        # Calculate means
        price_mean = sum(prices) / n
        demand_mean = sum(demands) / n
        
        # Calculate slope (b) and intercept (a)
        numerator = sum((prices[i] - price_mean) * (demands[i] - demand_mean) for i in range(n))
        denominator = sum((prices[i] - price_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return demand_mean, 0.0
        
        b = -abs(numerator / denominator)  # Slope should be negative for normal demand
        a = demand_mean - b * price_mean   # Intercept
        
        return max(0, a), abs(b)


class GeneticAlgorithmPricer(PricingAlgorithm):
    """Genetic algorithm optimization for pricing"""
    
    def __init__(self, 
                 population_size: int = 50,
                 generations: int = 100,
                 mutation_rate: float = 0.1,
                 crossover_rate: float = 0.8):
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.logger = get_logger(f"{__name__}.GeneticAlgorithmPricer")
    
    async def optimize_price(self, 
                           current_price: float, 
                           historical_data: List[PricePoint],
                           constraints: Dict[str, Any]) -> float:
        """Find optimal price using genetic algorithm"""
        
        min_price = constraints.get('min_price', current_price * 0.5)
        max_price = constraints.get('max_price', current_price * 2.0)
        
        # Initialize population
        population = [
            min_price + (max_price - min_price) * np.random.random()
            for _ in range(self.population_size)
        ]
        
        # Fit demand model from historical data
        demand_model = self._create_demand_model(historical_data)
        cost_per_unit = constraints.get('cost_per_unit', current_price * 0.3)
        
        # Evolution loop
        for generation in range(self.generations):
            # Calculate fitness (profit) for each individual
            fitness_scores = []
            for price in population:
                predicted_demand = demand_model(price)
                profit = (price - cost_per_unit) * predicted_demand
                fitness_scores.append(max(0, profit))
            
            # Selection and reproduction
            new_population = []
            
            # Elitism - keep best individuals
            elite_count = self.population_size // 10
            elite_indices = sorted(range(len(fitness_scores)), 
                                 key=lambda i: fitness_scores[i], 
                                 reverse=True)[:elite_count]
            
            for idx in elite_indices:
                new_population.append(population[idx])
            
            # Generate offspring
            while len(new_population) < self.population_size:
                if np.random.random() < self.crossover_rate:
                    # Crossover
                    parent1 = self._tournament_selection(population, fitness_scores)
                    parent2 = self._tournament_selection(population, fitness_scores)
                    child = (parent1 + parent2) / 2  # Simple arithmetic crossover
                else:
                    # Copy parent
                    child = self._tournament_selection(population, fitness_scores)
                
                # Mutation
                if np.random.random() < self.mutation_rate:
                    mutation_strength = (max_price - min_price) * 0.1
                    child += np.random.normal(0, mutation_strength)
                
                # Apply constraints
                child = max(min_price, min(max_price, child))
                new_population.append(child)
            
            population = new_population
        
        # Return best solution
        final_fitness = [
            max(0, (price - cost_per_unit) * demand_model(price))
            for price in population
        ]
        
        best_idx = max(range(len(final_fitness)), key=lambda i: final_fitness[i])
        optimal_price = population[best_idx]
        
        self.logger.info(f"Genetic algorithm optimization: {current_price:.2f} -> {optimal_price:.2f}")
        return optimal_price
    
    def _create_demand_model(self, historical_data: List[PricePoint]) -> callable:
        """Create demand prediction model from historical data"""
        if len(historical_data) < 2:
            # Default model - constant demand
            avg_demand = statistics.mean([p.demand for p in historical_data]) if historical_data else 100
            return lambda price: avg_demand
        
        # Fit exponential demand model: demand = a * exp(-b * price)
        prices = [p.price for p in historical_data]
        demands = [max(1, p.demand) for p in historical_data]  # Avoid log(0)
        
        # Linear regression on log-transformed data
        log_demands = [math.log(d) for d in demands]
        
        try:
            # Fit log(demand) = log(a) - b * price
            n = len(prices)
            price_mean = sum(prices) / n
            log_demand_mean = sum(log_demands) / n
            
            numerator = sum((prices[i] - price_mean) * (log_demands[i] - log_demand_mean) for i in range(n))
            denominator = sum((prices[i] - price_mean) ** 2 for i in range(n))
            
            if denominator > 0:
                b = -abs(numerator / denominator)  # Coefficient should be negative
                log_a = log_demand_mean - b * price_mean
                a = math.exp(log_a)
                
                return lambda price: max(0, a * math.exp(b * price))
            else:
                avg_demand = statistics.mean(demands)
                return lambda price: avg_demand
                
        except (ValueError, OverflowError):
            # Fallback to linear model
            avg_demand = statistics.mean(demands)
            return lambda price: avg_demand
    
    def _tournament_selection(self, population: List[float], fitness_scores: List[float]) -> float:
        """Tournament selection for genetic algorithm"""
        tournament_size = max(2, self.population_size // 10)
        tournament_indices = np.random.choice(len(population), tournament_size, replace=False)
        
        best_idx = max(tournament_indices, key=lambda i: fitness_scores[i])
        return population[best_idx]


class MultiArmedBanditPricer(PricingAlgorithm):
    """Multi-armed bandit approach for pricing optimization"""
    
    def __init__(self, exploration_rate: float = 0.1, decay_rate: float = 0.01):
        self.exploration_rate = exploration_rate
        self.decay_rate = decay_rate
        self.logger = get_logger(f"{__name__}.MultiArmedBanditPricer")
    
    async def optimize_price(self, 
                           current_price: float, 
                           historical_data: List[PricePoint],
                           constraints: Dict[str, Any]) -> float:
        """Select optimal price using epsilon-greedy multi-armed bandit"""
        
        min_price = constraints.get('min_price', current_price * 0.7)
        max_price = constraints.get('max_price', current_price * 1.5)
        
        # Create price arms (discretized price points)
        num_arms = 10
        price_arms = [
            min_price + (max_price - min_price) * i / (num_arms - 1)
            for i in range(num_arms)
        ]
        
        # Calculate average reward (profit) for each arm based on historical data
        arm_rewards = {}
        arm_counts = {}
        
        for arm_price in price_arms:
            rewards = []
            for data_point in historical_data:
                if abs(data_point.price - arm_price) < (max_price - min_price) / num_arms:
                    rewards.append(data_point.profit)
            
            if rewards:
                arm_rewards[arm_price] = statistics.mean(rewards)
                arm_counts[arm_price] = len(rewards)
            else:
                arm_rewards[arm_price] = 0.0
                arm_counts[arm_price] = 0
        
        # Epsilon-greedy selection with decay
        total_trials = sum(arm_counts.values())
        current_epsilon = self.exploration_rate * math.exp(-self.decay_rate * total_trials)
        
        if np.random.random() < current_epsilon:
            # Explore: choose random arm
            selected_price = np.random.choice(price_arms)
        else:
            # Exploit: choose best arm
            if arm_rewards:
                selected_price = max(arm_rewards.keys(), key=lambda p: arm_rewards[p])
            else:
                selected_price = current_price
        
        self.logger.info(f"Multi-armed bandit optimization: {current_price:.2f} -> {selected_price:.2f} (ε={current_epsilon:.3f})")
        return selected_price


class PricingOptimizer:
    """
    Advanced Pricing Optimization System
    
    Implements multiple optimization algorithms to find optimal pricing
    strategies that maximize revenue and profit.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Optimization algorithms
        self.algorithms = {
            OptimizationAlgorithm.GRADIENT_ASCENT: GradientAscentPricer(),
            OptimizationAlgorithm.GENETIC_ALGORITHM: GeneticAlgorithmPricer(),
            OptimizationAlgorithm.MULTI_ARMED_BANDIT: MultiArmedBanditPricer()
        }
        
        # Product demand curves
        self.demand_curves: Dict[str, DemandCurve] = {}
        
        # Optimization history
        self.optimization_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.default_algorithm = OptimizationAlgorithm.GRADIENT_ASCENT
        self.price_update_threshold = 0.05  # 5% minimum price change
        self.max_price_change = 0.20  # 20% maximum price change per optimization
        
        self.logger.info("Pricing Optimizer initialized")
    
    async def optimize_product_price(self,
                                   product_id: str,
                                   current_price: float,
                                   historical_data: List[PricePoint],
                                   constraints: Dict[str, Any] = None,
                                   algorithm: OptimizationAlgorithm = None) -> Dict[str, Any]:
        """Optimize price for a specific product"""
        
        algorithm = algorithm or self.default_algorithm
        constraints = constraints or {}
        
        # Set default constraints
        if 'min_price' not in constraints:
            constraints['min_price'] = current_price * (1 - self.max_price_change)
        if 'max_price' not in constraints:
            constraints['max_price'] = current_price * (1 + self.max_price_change)
        
        # Get optimization algorithm
        optimizer = self.algorithms.get(algorithm)
        if not optimizer:
            raise OptimizationError(f"Unknown algorithm: {algorithm}")
        
        # Run optimization
        start_time = datetime.now()
        try:
            optimal_price = await optimizer.optimize_price(current_price, historical_data, constraints)
        except Exception as e:
            self.logger.error(f"Optimization failed: {e}")
            optimal_price = current_price
        
        # Calculate price change
        price_change = optimal_price - current_price
        price_change_percent = (price_change / current_price * 100) if current_price > 0 else 0
        
        # Determine if price should be updated
        should_update = abs(price_change_percent) >= (self.price_update_threshold * 100)
        
        # Update demand curve
        if product_id not in self.demand_curves:
            self.demand_curves[product_id] = DemandCurve(product_id=product_id)
        
        demand_curve = self.demand_curves[product_id]
        demand_curve.price_points.extend(historical_data)
        demand_curve.calculate_elasticity()
        demand_curve.find_optimal_prices()
        
        # Create optimization result
        result = {
            'product_id': product_id,
            'algorithm': algorithm.value,
            'current_price': current_price,
            'optimal_price': optimal_price,
            'price_change': price_change,
            'price_change_percent': price_change_percent,
            'should_update': should_update,
            'constraints': constraints,
            'demand_elasticity': demand_curve.elasticity,
            'elasticity_category': demand_curve.elasticity_category.value if demand_curve.elasticity_category else None,
            'optimization_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
            'timestamp': datetime.now().isoformat()
        }
        
        # Add to history
        self.optimization_history.append(result)
        
        self.logger.info(f"Price optimization for {product_id}: ${current_price:.2f} -> ${optimal_price:.2f} ({price_change_percent:+.1f}%)")
        return result
    
    async def run_portfolio_optimization(self,
                                       products: List[Dict[str, Any]],
                                       algorithm: OptimizationAlgorithm = None) -> Dict[str, Any]:
        """Optimize prices for multiple products simultaneously"""
        
        results = {
            'total_products': len(products),
            'optimized_products': 0,
            'total_revenue_change': 0.0,
            'product_results': [],
            'algorithm': algorithm.value if algorithm else self.default_algorithm.value,
            'timestamp': datetime.now().isoformat()
        }
        
        for product in products:
            try:
                product_result = await self.optimize_product_price(
                    product_id=product['id'],
                    current_price=product['current_price'],
                    historical_data=product.get('historical_data', []),
                    constraints=product.get('constraints', {}),
                    algorithm=algorithm
                )
                
                results['product_results'].append(product_result)
                
                if product_result['should_update']:
                    results['optimized_products'] += 1
                    # Estimate revenue impact
                    estimated_impact = self._estimate_revenue_impact(product_result)
                    results['total_revenue_change'] += estimated_impact
                
            except Exception as e:
                self.logger.error(f"Failed to optimize product {product.get('id', 'unknown')}: {e}")
                results['product_results'].append({
                    'product_id': product.get('id', 'unknown'),
                    'error': str(e)
                })
        
        self.logger.info(f"Portfolio optimization completed: {results['optimized_products']}/{results['total_products']} products optimized")
        return results
    
    def get_pricing_recommendations(self, product_id: str) -> Dict[str, Any]:
        """Get comprehensive pricing recommendations for a product"""
        
        demand_curve = self.demand_curves.get(product_id)
        if not demand_curve:
            return {'error': 'No demand data available for product'}
        
        recommendations = {
            'product_id': product_id,
            'current_analysis': {},
            'recommended_strategies': [],
            'elasticity_insights': {},
            'optimal_prices': demand_curve.find_optimal_prices(),
            'risk_assessment': {}
        }
        
        # Elasticity insights
        if demand_curve.elasticity is not None:
            recommendations['elasticity_insights'] = {
                'elasticity': demand_curve.elasticity,
                'category': demand_curve.elasticity_category.value,
                'interpretation': self._interpret_elasticity(demand_curve.elasticity_category)
            }
        
        # Strategy recommendations based on elasticity
        if demand_curve.elasticity_category == PriceElasticity.HIGHLY_ELASTIC:
            recommendations['recommended_strategies'].extend([
                "Consider penetration pricing to gain market share",
                "Focus on value communication to reduce price sensitivity",
                "Implement competitive pricing monitoring",
                "Test freemium or trial offerings"
            ])
        elif demand_curve.elasticity_category == PriceElasticity.INELASTIC:
            recommendations['recommended_strategies'].extend([
                "Premium pricing strategy may be effective",
                "Regular price optimization can increase profit",
                "Consider value-based pricing approach",
                "Bundle products to increase average order value"
            ])
        else:
            recommendations['recommended_strategies'].extend([
                "Dynamic pricing based on market conditions",
                "A/B test different price points",
                "Monitor competitive pricing closely",
                "Optimize for different customer segments"
            ])
        
        # Risk assessment
        if len(demand_curve.price_points) > 5:
            price_variance = statistics.stdev([p.price for p in demand_curve.price_points])
            demand_variance = statistics.stdev([p.demand for p in demand_curve.price_points])
            
            recommendations['risk_assessment'] = {
                'price_volatility': 'high' if price_variance > 10 else 'medium' if price_variance > 5 else 'low',
                'demand_volatility': 'high' if demand_variance > 50 else 'medium' if demand_variance > 20 else 'low',
                'optimization_confidence': 'high' if len(demand_curve.price_points) > 20 else 'medium' if len(demand_curve.price_points) > 10 else 'low'
            }
        
        return recommendations
    
    def _estimate_revenue_impact(self, optimization_result: Dict[str, Any]) -> float:
        """Estimate revenue impact of price optimization"""
        
        # Simple estimation based on price change and elasticity
        price_change_percent = optimization_result.get('price_change_percent', 0)
        elasticity = optimization_result.get('demand_elasticity', -1.0)
        
        if elasticity is None:
            elasticity = -1.0  # Default elasticity
        
        # Estimated demand change
        demand_change_percent = elasticity * price_change_percent
        
        # Estimated revenue change (simplified)
        revenue_change_percent = price_change_percent + demand_change_percent
        
        # Return relative change (would need baseline revenue for absolute impact)
        return revenue_change_percent
    
    def _interpret_elasticity(self, elasticity_category: PriceElasticity) -> str:
        """Provide interpretation of price elasticity"""
        
        interpretations = {
            PriceElasticity.HIGHLY_ELASTIC: "Demand is very sensitive to price changes. Small price increases may significantly reduce sales.",
            PriceElasticity.ELASTIC: "Demand is sensitive to price changes. Price optimization should focus on finding the sweet spot.",
            PriceElasticity.MODERATELY_ELASTIC: "Demand has moderate sensitivity to price. Regular optimization can improve performance.",
            PriceElasticity.INELASTIC: "Demand is not very sensitive to price changes. Premium pricing strategies may be effective."
        }
        
        return interpretations.get(elasticity_category, "Unknown elasticity category")
    
    async def simulate_price_scenarios(self,
                                     product_id: str,
                                     base_price: float,
                                     scenarios: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Simulate different pricing scenarios"""
        
        demand_curve = self.demand_curves.get(product_id)
        if not demand_curve:
            return {'error': 'No demand data available for product'}
        
        # Create demand prediction model
        if not demand_curve.price_points:
            return {'error': 'No price points available for simulation'}
        
        simulation_results = {
            'product_id': product_id,
            'base_price': base_price,
            'scenarios': []
        }
        
        for scenario in scenarios:
            scenario_price = scenario.get('price', base_price)
            scenario_name = scenario.get('name', f'Price ${scenario_price:.2f}')
            
            # Predict demand using closest historical data point
            closest_point = min(demand_curve.price_points, 
                              key=lambda p: abs(p.price - scenario_price))
            
            # Adjust demand based on price difference (using elasticity if available)
            demand_adjustment = 1.0
            if demand_curve.elasticity:
                price_diff_percent = (scenario_price - closest_point.price) / closest_point.price * 100
                demand_change_percent = -demand_curve.elasticity * price_diff_percent
                demand_adjustment = 1 + (demand_change_percent / 100)
            
            predicted_demand = max(0, int(closest_point.demand * demand_adjustment))
            predicted_revenue = scenario_price * predicted_demand
            
            # Estimate profit (simplified)
            cost_per_unit = scenario.get('cost_per_unit', scenario_price * 0.3)
            predicted_profit = (scenario_price - cost_per_unit) * predicted_demand
            
            scenario_result = {
                'name': scenario_name,
                'price': scenario_price,
                'predicted_demand': predicted_demand,
                'predicted_revenue': predicted_revenue,
                'predicted_profit': predicted_profit,
                'profit_margin': (predicted_profit / predicted_revenue * 100) if predicted_revenue > 0 else 0,
                'demand_adjustment': demand_adjustment
            }
            
            simulation_results['scenarios'].append(scenario_result)
        
        # Rank scenarios by profit
        simulation_results['scenarios'].sort(key=lambda s: s['predicted_profit'], reverse=True)
        simulation_results['best_scenario'] = simulation_results['scenarios'][0] if simulation_results['scenarios'] else None
        
        return simulation_results