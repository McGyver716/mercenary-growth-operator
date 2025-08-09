"""
Cryptocurrency Trading Automation - Automated crypto trading for revenue generation.

This module implements a comprehensive cryptocurrency trading system with automated
strategies, risk management, portfolio optimization, and real-time market analysis
for generating revenue through cryptocurrency trading.
"""

import asyncio
import logging
import math
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import statistics
from collections import defaultdict, deque
import threading
import time
import random

from ..utils.logging import get_logger
from ..utils.exceptions import RevenueError, ValidationError


class TradingStrategy(Enum):
    HODL = "hodl"
    DCA = "dollar_cost_averaging"
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    ARBITRAGE = "arbitrage"
    GRID_TRADING = "grid_trading"
    SCALPING = "scalping"
    SWING_TRADING = "swing_trading"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    TRAILING_STOP = "trailing_stop"


class OrderStatus(Enum):
    PENDING = "pending"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class RiskLevel(Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"
    EXTREME = "extreme"


@dataclass
class CryptoCurrency:
    """Cryptocurrency asset information"""
    symbol: str = ""
    name: str = ""
    current_price: float = 0.0
    price_change_24h: float = 0.0
    volume_24h: float = 0.0
    market_cap: float = 0.0
    
    # Technical indicators
    rsi: float = 50.0
    sma_20: float = 0.0
    sma_50: float = 0.0
    ema_12: float = 0.0
    ema_26: float = 0.0
    macd: float = 0.0
    bollinger_upper: float = 0.0
    bollinger_lower: float = 0.0
    
    # Market data
    last_updated: datetime = field(default_factory=datetime.now)
    price_history: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    def update_price(self, new_price: float):
        """Update price and calculate indicators"""
        self.current_price = new_price
        self.price_history.append({
            'price': new_price,
            'timestamp': datetime.now()
        })
        self.last_updated = datetime.now()
        
        # Calculate basic indicators if we have enough data
        if len(self.price_history) > 20:
            self._calculate_indicators()
    
    def _calculate_indicators(self):
        """Calculate technical indicators"""
        prices = [p['price'] for p in self.price_history]
        
        # Simple Moving Averages
        if len(prices) >= 20:
            self.sma_20 = statistics.mean(prices[-20:])
        if len(prices) >= 50:
            self.sma_50 = statistics.mean(prices[-50:])
        
        # RSI calculation (simplified)
        if len(prices) >= 14:
            gains = []
            losses = []
            for i in range(1, 15):  # Last 14 periods
                change = prices[-(15-i)] - prices[-(16-i)]
                if change > 0:
                    gains.append(change)
                    losses.append(0)
                else:
                    gains.append(0)
                    losses.append(abs(change))
            
            avg_gain = statistics.mean(gains) if gains else 0
            avg_loss = statistics.mean(losses) if losses else 0
            
            if avg_loss > 0:
                rs = avg_gain / avg_loss
                self.rsi = 100 - (100 / (1 + rs))
            else:
                self.rsi = 100
        
        # Bollinger Bands (simplified)
        if len(prices) >= 20:
            sma = self.sma_20
            variance = statistics.variance(prices[-20:])
            std_dev = math.sqrt(variance)
            self.bollinger_upper = sma + (2 * std_dev)
            self.bollinger_lower = sma - (2 * std_dev)


@dataclass
class TradingOrder:
    """Trading order representation"""
    id: str = field(default_factory=lambda: str(uuid4()))
    symbol: str = ""
    side: OrderSide = OrderSide.BUY
    order_type: OrderType = OrderType.MARKET
    quantity: float = 0.0
    price: Optional[float] = None
    
    # Status
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    average_fill_price: float = 0.0
    
    # Risk management
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    
    # Execution
    strategy: TradingStrategy = TradingStrategy.MOMENTUM
    created_at: datetime = field(default_factory=datetime.now)
    filled_at: Optional[datetime] = None
    
    # Fees and costs
    fee_rate: float = 0.001  # 0.1% default fee
    total_cost: float = 0.0
    net_proceeds: float = 0.0
    
    @property
    def is_complete(self) -> bool:
        return self.status in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]
    
    @property
    def fill_percentage(self) -> float:
        return (self.filled_quantity / self.quantity * 100) if self.quantity > 0 else 0


@dataclass
class Portfolio:
    """Cryptocurrency portfolio"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = "Default Portfolio"
    
    # Holdings
    holdings: Dict[str, float] = field(default_factory=dict)  # symbol -> quantity
    cash_balance: float = 1000.0  # Starting cash
    
    # Performance tracking
    total_value: float = 1000.0
    initial_value: float = 1000.0
    total_return: float = 0.0
    total_return_percentage: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    volatility: float = 0.0
    sharpe_ratio: float = 0.0
    
    # Trade history
    completed_orders: List[TradingOrder] = field(default_factory=list)
    profit_loss_history: List[float] = field(default_factory=list)
    
    # Portfolio settings
    max_position_size: float = 0.1  # 10% max position size
    risk_level: RiskLevel = RiskLevel.MODERATE
    
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def update_value(self, crypto_prices: Dict[str, float]):
        """Update portfolio value based on current prices"""
        portfolio_value = self.cash_balance
        
        for symbol, quantity in self.holdings.items():
            if symbol in crypto_prices:
                portfolio_value += quantity * crypto_prices[symbol]
        
        self.total_value = portfolio_value
        self.total_return = portfolio_value - self.initial_value
        self.total_return_percentage = (self.total_return / self.initial_value * 100) if self.initial_value > 0 else 0
        self.updated_at = datetime.now()
    
    def add_trade(self, order: TradingOrder):
        """Add completed trade to portfolio"""
        if order.status == OrderStatus.FILLED:
            self.completed_orders.append(order)
            
            # Calculate P&L
            if order.side == OrderSide.BUY:
                pnl = -order.total_cost
            else:
                pnl = order.net_proceeds
            
            self.profit_loss_history.append(pnl)
    
    def get_position_size(self, symbol: str) -> float:
        """Get current position size for a symbol as percentage of portfolio"""
        if symbol not in self.holdings or self.total_value == 0:
            return 0.0
        
        # This would need current price to calculate accurately
        # Simplified calculation
        return self.holdings[symbol] / self.total_value


@dataclass
class TradingSignal:
    """Trading signal generated by strategy"""
    id: str = field(default_factory=lambda: str(uuid4()))
    symbol: str = ""
    action: str = ""  # buy, sell, hold
    strength: float = 0.0  # 0-1 signal strength
    price_target: Optional[float] = None
    stop_loss: Optional[float] = None
    
    # Signal details
    strategy: TradingStrategy = TradingStrategy.MOMENTUM
    indicators: Dict[str, float] = field(default_factory=dict)
    reasoning: str = ""
    
    # Timing
    generated_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    
    @property
    def is_expired(self) -> bool:
        return self.expires_at and datetime.now() > self.expires_at
    
    @property
    def is_buy_signal(self) -> bool:
        return self.action.lower() == 'buy'
    
    @property
    def is_sell_signal(self) -> bool:
        return self.action.lower() == 'sell'


class TechnicalAnalyzer:
    """Technical analysis for trading signals"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.TechnicalAnalyzer")
    
    def analyze_momentum(self, crypto: CryptoCurrency) -> TradingSignal:
        """Generate momentum-based trading signal"""
        
        signal_strength = 0.0
        action = "hold"
        reasoning = "Insufficient momentum signal"
        
        indicators = {
            'rsi': crypto.rsi,
            'price_change_24h': crypto.price_change_24h,
            'sma_20': crypto.sma_20,
            'current_price': crypto.current_price
        }
        
        # RSI-based momentum
        if crypto.rsi < 30:  # Oversold
            signal_strength += 0.3
            if crypto.price_change_24h > -5:  # Not falling too fast
                signal_strength += 0.2
                action = "buy"
                reasoning = "Oversold condition with stabilizing price"
        
        elif crypto.rsi > 70:  # Overbought
            signal_strength += 0.3
            if crypto.price_change_24h > 5:  # Rising fast
                signal_strength += 0.2
                action = "sell"
                reasoning = "Overbought condition with strong upward momentum"
        
        # Price vs SMA momentum
        if crypto.sma_20 > 0 and crypto.current_price > 0:
            price_vs_sma = (crypto.current_price - crypto.sma_20) / crypto.sma_20
            
            if price_vs_sma > 0.05:  # 5% above SMA
                if action != "sell":
                    signal_strength += 0.2
                    action = "buy"
                    reasoning += " - Price above 20-day average"
            
            elif price_vs_sma < -0.05:  # 5% below SMA
                signal_strength += 0.2
                if action != "buy":
                    action = "sell"
                    reasoning += " - Price below 20-day average"
        
        # 24h price change momentum
        if abs(crypto.price_change_24h) > 10:  # Strong 24h movement
            signal_strength += 0.3
            if crypto.price_change_24h > 0 and action == "buy":
                reasoning += " - Strong positive momentum"
            elif crypto.price_change_24h < 0 and action == "sell":
                reasoning += " - Strong negative momentum"
        
        return TradingSignal(
            symbol=crypto.symbol,
            action=action,
            strength=min(1.0, signal_strength),
            strategy=TradingStrategy.MOMENTUM,
            indicators=indicators,
            reasoning=reasoning,
            expires_at=datetime.now() + timedelta(hours=1)
        )
    
    def analyze_mean_reversion(self, crypto: CryptoCurrency) -> TradingSignal:
        """Generate mean reversion trading signal"""
        
        signal_strength = 0.0
        action = "hold"
        reasoning = "No mean reversion opportunity"
        
        indicators = {
            'rsi': crypto.rsi,
            'bollinger_upper': crypto.bollinger_upper,
            'bollinger_lower': crypto.bollinger_lower,
            'current_price': crypto.current_price,
            'sma_20': crypto.sma_20
        }
        
        # Bollinger Bands mean reversion
        if crypto.bollinger_upper > 0 and crypto.bollinger_lower > 0:
            if crypto.current_price <= crypto.bollinger_lower:
                # Price at lower band - potential buy
                signal_strength += 0.4
                action = "buy"
                reasoning = "Price at lower Bollinger Band - potential reversal up"
                
                # Confirm with RSI
                if crypto.rsi < 40:
                    signal_strength += 0.3
                    reasoning += " with oversold RSI"
            
            elif crypto.current_price >= crypto.bollinger_upper:
                # Price at upper band - potential sell
                signal_strength += 0.4
                action = "sell"
                reasoning = "Price at upper Bollinger Band - potential reversal down"
                
                # Confirm with RSI
                if crypto.rsi > 60:
                    signal_strength += 0.3
                    reasoning += " with overbought RSI"
        
        # Extreme RSI mean reversion
        if crypto.rsi <= 20:  # Very oversold
            signal_strength += 0.5
            action = "buy"
            reasoning = "Extremely oversold RSI - mean reversion likely"
        elif crypto.rsi >= 80:  # Very overbought
            signal_strength += 0.5
            action = "sell"
            reasoning = "Extremely overbought RSI - mean reversion likely"
        
        return TradingSignal(
            symbol=crypto.symbol,
            action=action,
            strength=min(1.0, signal_strength),
            strategy=TradingStrategy.MEAN_REVERSION,
            indicators=indicators,
            reasoning=reasoning,
            expires_at=datetime.now() + timedelta(hours=2)
        )
    
    def analyze_dca_signal(self, crypto: CryptoCurrency, last_buy_price: Optional[float] = None) -> TradingSignal:
        """Generate dollar-cost averaging signal"""
        
        signal_strength = 0.5  # DCA is consistent
        action = "buy"
        reasoning = "Dollar-cost averaging strategy - regular purchase"
        
        indicators = {
            'current_price': crypto.current_price,
            'price_change_24h': crypto.price_change_24h,
            'volatility': abs(crypto.price_change_24h)
        }
        
        # Adjust strength based on market conditions
        if crypto.price_change_24h < -10:  # Big dip
            signal_strength = 0.8
            reasoning = "DCA with market dip - good entry opportunity"
        elif crypto.price_change_24h > 15:  # Big pump
            signal_strength = 0.2
            reasoning = "DCA but market is pumping - reduced position"
        
        # If we have last buy price, adjust for current price level
        if last_buy_price and last_buy_price > 0:
            price_diff = (crypto.current_price - last_buy_price) / last_buy_price
            if price_diff < -0.1:  # 10% below last buy
                signal_strength = 0.9
                reasoning = "DCA - price significantly below last purchase"
        
        return TradingSignal(
            symbol=crypto.symbol,
            action=action,
            strength=signal_strength,
            strategy=TradingStrategy.DCA,
            indicators=indicators,
            reasoning=reasoning,
            expires_at=datetime.now() + timedelta(hours=24)
        )


class RiskManager:
    """Risk management for trading operations"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.RiskManager")
    
    def calculate_position_size(self, 
                              portfolio: Portfolio, 
                              signal: TradingSignal,
                              current_price: float) -> float:
        """Calculate appropriate position size based on risk management"""
        
        if portfolio.risk_level == RiskLevel.CONSERVATIVE:
            max_risk_per_trade = 0.01  # 1% of portfolio
            max_position_size = 0.05   # 5% max position
        elif portfolio.risk_level == RiskLevel.MODERATE:
            max_risk_per_trade = 0.02  # 2% of portfolio
            max_position_size = 0.10   # 10% max position
        elif portfolio.risk_level == RiskLevel.AGGRESSIVE:
            max_risk_per_trade = 0.05  # 5% of portfolio
            max_position_size = 0.20   # 20% max position
        else:  # EXTREME
            max_risk_per_trade = 0.10  # 10% of portfolio
            max_position_size = 0.30   # 30% max position
        
        # Calculate position size based on signal strength
        base_position_size = max_position_size * signal.strength
        
        # Adjust for current portfolio allocation
        current_position = portfolio.get_position_size(signal.symbol)
        if current_position >= max_position_size:
            return 0.0  # Already at max position
        
        available_allocation = max_position_size - current_position
        position_size = min(base_position_size, available_allocation)
        
        # Calculate quantity based on available cash
        position_value = portfolio.total_value * position_size
        available_cash = portfolio.cash_balance
        
        if position_value > available_cash:
            position_value = available_cash * 0.95  # Leave 5% cash buffer
        
        quantity = position_value / current_price if current_price > 0 else 0
        
        return quantity
    
    def calculate_stop_loss(self, 
                          entry_price: float, 
                          side: OrderSide,
                          risk_level: RiskLevel) -> float:
        """Calculate stop loss price"""
        
        if risk_level == RiskLevel.CONSERVATIVE:
            stop_loss_pct = 0.05  # 5% stop loss
        elif risk_level == RiskLevel.MODERATE:
            stop_loss_pct = 0.08  # 8% stop loss
        elif risk_level == RiskLevel.AGGRESSIVE:
            stop_loss_pct = 0.12  # 12% stop loss
        else:  # EXTREME
            stop_loss_pct = 0.20  # 20% stop loss
        
        if side == OrderSide.BUY:
            return entry_price * (1 - stop_loss_pct)
        else:  # SELL
            return entry_price * (1 + stop_loss_pct)
    
    def calculate_take_profit(self, 
                            entry_price: float, 
                            side: OrderSide,
                            risk_level: RiskLevel) -> float:
        """Calculate take profit price"""
        
        # Risk/reward ratios
        if risk_level == RiskLevel.CONSERVATIVE:
            reward_ratio = 1.5  # 1.5:1 reward:risk
        elif risk_level == RiskLevel.MODERATE:
            reward_ratio = 2.0  # 2:1 reward:risk
        elif risk_level == RiskLevel.AGGRESSIVE:
            reward_ratio = 2.5  # 2.5:1 reward:risk
        else:  # EXTREME
            reward_ratio = 3.0  # 3:1 reward:risk
        
        if side == OrderSide.BUY:
            stop_loss = self.calculate_stop_loss(entry_price, side, risk_level)
            risk_amount = entry_price - stop_loss
            return entry_price + (risk_amount * reward_ratio)
        else:  # SELL
            stop_loss = self.calculate_stop_loss(entry_price, side, risk_level)
            risk_amount = stop_loss - entry_price
            return entry_price - (risk_amount * reward_ratio)


class CryptoTradingBot:
    """
    Automated Cryptocurrency Trading Bot
    
    Implements automated trading strategies with risk management,
    portfolio optimization, and real-time market analysis for
    generating revenue through cryptocurrency trading.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Core components
        self.technical_analyzer = TechnicalAnalyzer()
        self.risk_manager = RiskManager()
        
        # Market data
        self.cryptocurrencies: Dict[str, CryptoCurrency] = {}
        self.portfolios: Dict[str, Portfolio] = {}
        
        # Trading state
        self.active_orders: List[TradingOrder] = []
        self.completed_orders: List[TradingOrder] = []
        self.trading_signals: List[TradingSignal] = []
        
        # Bot control
        self.is_trading_enabled = False
        self.trading_thread: Optional[threading.Thread] = None
        self.price_update_thread: Optional[threading.Thread] = None
        
        # Configuration
        self.default_strategy = TradingStrategy.MOMENTUM
        self.update_interval_seconds = self.config.get('update_interval_seconds', 60)
        self.max_concurrent_trades = self.config.get('max_concurrent_trades', 5)
        
        # Initialize system
        self._initialize_default_cryptocurrencies()
        self._initialize_default_portfolio()
        
        self.logger.info("Crypto Trading Bot initialized")
    
    def start_trading(self, portfolio_id: Optional[str] = None):
        """Start automated trading"""
        
        if self.is_trading_enabled:
            self.logger.warning("Trading is already enabled")
            return
        
        portfolio = None
        if portfolio_id:
            portfolio = self.portfolios.get(portfolio_id)
            if not portfolio:
                raise ValidationError(f"Portfolio {portfolio_id} not found")
        else:
            portfolio = next(iter(self.portfolios.values())) if self.portfolios else None
        
        if not portfolio:
            raise ValidationError("No portfolio available for trading")
        
        self.is_trading_enabled = True
        
        # Start price update thread
        self.price_update_thread = threading.Thread(target=self._price_update_worker, daemon=True)
        self.price_update_thread.start()
        
        # Start trading thread
        self.trading_thread = threading.Thread(target=self._trading_worker, args=(portfolio,), daemon=True)
        self.trading_thread.start()
        
        self.logger.info(f"Started automated trading with portfolio: {portfolio.name}")
    
    def stop_trading(self):
        """Stop automated trading"""
        
        self.is_trading_enabled = False
        
        # Wait for threads to finish
        if self.trading_thread and self.trading_thread.is_alive():
            self.trading_thread.join(timeout=10)
        
        if self.price_update_thread and self.price_update_thread.is_alive():
            self.price_update_thread.join(timeout=5)
        
        self.logger.info("Stopped automated trading")
    
    def create_portfolio(self, 
                        name: str,
                        initial_balance: float = 1000.0,
                        risk_level: RiskLevel = RiskLevel.MODERATE) -> str:
        """Create a new trading portfolio"""
        
        portfolio = Portfolio(
            name=name,
            cash_balance=initial_balance,
            initial_value=initial_balance,
            total_value=initial_balance,
            risk_level=risk_level
        )
        
        self.portfolios[portfolio.id] = portfolio
        
        self.logger.info(f"Created portfolio: {name} with ${initial_balance:.2f}")
        return portfolio.id
    
    def get_portfolio_performance(self, portfolio_id: str) -> Dict[str, Any]:
        """Get comprehensive portfolio performance metrics"""
        
        portfolio = self.portfolios.get(portfolio_id)
        if not portfolio:
            raise ValidationError(f"Portfolio {portfolio_id} not found")
        
        # Update portfolio value
        current_prices = {symbol: crypto.current_price for symbol, crypto in self.cryptocurrencies.items()}
        portfolio.update_value(current_prices)
        
        # Calculate performance metrics
        total_trades = len(portfolio.completed_orders)
        winning_trades = len([order for order in portfolio.completed_orders 
                            if self._calculate_trade_pnl(order) > 0])
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        # Calculate Sharpe ratio (simplified)
        if len(portfolio.profit_loss_history) > 1:
            returns = portfolio.profit_loss_history
            avg_return = statistics.mean(returns)
            return_volatility = statistics.stdev(returns)
            portfolio.sharpe_ratio = (avg_return / return_volatility) if return_volatility > 0 else 0
        
        # Holdings breakdown
        holdings_value = {}
        for symbol, quantity in portfolio.holdings.items():
            if symbol in current_prices:
                value = quantity * current_prices[symbol]
                holdings_value[symbol] = {
                    'quantity': quantity,
                    'current_price': current_prices[symbol],
                    'value': value,
                    'percentage': (value / portfolio.total_value * 100) if portfolio.total_value > 0 else 0
                }
        
        performance = {
            'portfolio_id': portfolio_id,
            'name': portfolio.name,
            'current_value': portfolio.total_value,
            'initial_value': portfolio.initial_value,
            'total_return': portfolio.total_return,
            'total_return_percentage': portfolio.total_return_percentage,
            'cash_balance': portfolio.cash_balance,
            'holdings': holdings_value,
            'performance_metrics': {
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'win_rate': win_rate,
                'sharpe_ratio': portfolio.sharpe_ratio,
                'max_drawdown': portfolio.max_drawdown
            },
            'risk_level': portfolio.risk_level.value,
            'last_updated': portfolio.updated_at.isoformat()
        }
        
        return performance
    
    def get_trading_signals(self, 
                          symbol: Optional[str] = None,
                          strategy: Optional[TradingStrategy] = None) -> List[Dict[str, Any]]:
        """Get current trading signals"""
        
        signals = self.trading_signals.copy()
        
        # Filter by symbol
        if symbol:
            signals = [s for s in signals if s.symbol == symbol]
        
        # Filter by strategy
        if strategy:
            signals = [s for s in signals if s.strategy == strategy]
        
        # Remove expired signals
        signals = [s for s in signals if not s.is_expired]
        
        # Convert to dict format
        signal_data = []
        for signal in signals:
            signal_data.append({
                'id': signal.id,
                'symbol': signal.symbol,
                'action': signal.action,
                'strength': signal.strength,
                'strategy': signal.strategy.value,
                'reasoning': signal.reasoning,
                'price_target': signal.price_target,
                'stop_loss': signal.stop_loss,
                'generated_at': signal.generated_at.isoformat(),
                'expires_at': signal.expires_at.isoformat() if signal.expires_at else None
            })
        
        return signal_data
    
    def execute_manual_trade(self, 
                           portfolio_id: str,
                           symbol: str,
                           side: OrderSide,
                           quantity: float,
                           order_type: OrderType = OrderType.MARKET,
                           price: Optional[float] = None) -> str:
        """Execute a manual trade"""
        
        portfolio = self.portfolios.get(portfolio_id)
        if not portfolio:
            raise ValidationError(f"Portfolio {portfolio_id} not found")
        
        crypto = self.cryptocurrencies.get(symbol)
        if not crypto:
            raise ValidationError(f"Cryptocurrency {symbol} not found")
        
        # Create order
        order = TradingOrder(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            strategy=TradingStrategy.MOMENTUM  # Default for manual trades
        )
        
        # Execute order
        success = self._execute_order(order, portfolio)
        
        if success:
            self.logger.info(f"Executed manual trade: {side.value} {quantity} {symbol}")
            return order.id
        else:
            raise RevenueError("Failed to execute manual trade")
    
    def get_market_overview(self) -> Dict[str, Any]:
        """Get market overview and analysis"""
        
        total_market_cap = sum(crypto.market_cap for crypto in self.cryptocurrencies.values())
        
        # Top performers
        top_gainers = sorted(
            [crypto for crypto in self.cryptocurrencies.values()],
            key=lambda x: x.price_change_24h,
            reverse=True
        )[:5]
        
        top_losers = sorted(
            [crypto for crypto in self.cryptocurrencies.values()],
            key=lambda x: x.price_change_24h
        )[:5]
        
        # Market sentiment indicators
        avg_rsi = statistics.mean([crypto.rsi for crypto in self.cryptocurrencies.values() if crypto.rsi > 0])
        
        if avg_rsi > 60:
            market_sentiment = "overbought"
        elif avg_rsi < 40:
            market_sentiment = "oversold"
        else:
            market_sentiment = "neutral"
        
        # Active trades summary
        active_buy_orders = len([order for order in self.active_orders if order.side == OrderSide.BUY])
        active_sell_orders = len([order for order in self.active_orders if order.side == OrderSide.SELL])
        
        overview = {
            'market_data': {
                'total_market_cap': total_market_cap,
                'tracked_assets': len(self.cryptocurrencies),
                'average_rsi': avg_rsi,
                'market_sentiment': market_sentiment
            },
            'top_gainers': [
                {
                    'symbol': crypto.symbol,
                    'name': crypto.name,
                    'price': crypto.current_price,
                    'change_24h': crypto.price_change_24h
                }
                for crypto in top_gainers
            ],
            'top_losers': [
                {
                    'symbol': crypto.symbol,
                    'name': crypto.name,
                    'price': crypto.current_price,
                    'change_24h': crypto.price_change_24h
                }
                for crypto in top_losers
            ],
            'trading_activity': {
                'active_orders': len(self.active_orders),
                'active_buy_orders': active_buy_orders,
                'active_sell_orders': active_sell_orders,
                'completed_orders_today': len([
                    order for order in self.completed_orders
                    if order.filled_at and (datetime.now() - order.filled_at).days == 0
                ]),
                'is_trading_enabled': self.is_trading_enabled
            },
            'recent_signals': len([s for s in self.trading_signals if not s.is_expired]),
            'last_updated': datetime.now().isoformat()
        }
        
        return overview
    
    def _initialize_default_cryptocurrencies(self):
        """Initialize default cryptocurrency tracking"""
        
        default_cryptos = [
            {'symbol': 'BTC', 'name': 'Bitcoin', 'price': 45000},
            {'symbol': 'ETH', 'name': 'Ethereum', 'price': 3000},
            {'symbol': 'ADA', 'name': 'Cardano', 'price': 0.50},
            {'symbol': 'SOL', 'name': 'Solana', 'price': 100},
            {'symbol': 'DOT', 'name': 'Polkadot', 'price': 25},
            {'symbol': 'MATIC', 'name': 'Polygon', 'price': 1.20},
            {'symbol': 'AVAX', 'name': 'Avalanche', 'price': 80},
            {'symbol': 'LINK', 'name': 'Chainlink', 'price': 15}
        ]
        
        for crypto_data in default_cryptos:
            crypto = CryptoCurrency(
                symbol=crypto_data['symbol'],
                name=crypto_data['name'],
                current_price=crypto_data['price']
            )
            crypto.update_price(crypto_data['price'])
            self.cryptocurrencies[crypto.symbol] = crypto
    
    def _initialize_default_portfolio(self):
        """Initialize default trading portfolio"""
        
        portfolio_id = self.create_portfolio(
            name="Main Trading Portfolio",
            initial_balance=5000.0,
            risk_level=RiskLevel.MODERATE
        )
        
        self.logger.info(f"Initialized default portfolio: {portfolio_id}")
    
    def _price_update_worker(self):
        """Background worker to update cryptocurrency prices"""
        
        self.logger.info("Started price update worker")
        
        while self.is_trading_enabled:
            try:
                for symbol, crypto in self.cryptocurrencies.items():
                    # Simulate price updates (in real implementation, would fetch from API)
                    price_change = random.uniform(-0.05, 0.05)  # ±5% random change
                    new_price = crypto.current_price * (1 + price_change)
                    crypto.update_price(new_price)
                    crypto.price_change_24h = price_change * 100
                
                time.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error in price update worker: {e}")
                time.sleep(60)
        
        self.logger.info("Price update worker stopped")
    
    def _trading_worker(self, portfolio: Portfolio):
        """Main trading worker loop"""
        
        self.logger.info(f"Started trading worker for portfolio: {portfolio.name}")
        
        while self.is_trading_enabled:
            try:
                # Generate trading signals
                self._generate_trading_signals()
                
                # Process signals and execute trades
                self._process_trading_signals(portfolio)
                
                # Update portfolio value
                current_prices = {symbol: crypto.current_price for symbol, crypto in self.cryptocurrencies.items()}
                portfolio.update_value(current_prices)
                
                # Clean up old signals
                self._cleanup_expired_signals()
                
                time.sleep(self.update_interval_seconds)
                
            except Exception as e:
                self.logger.error(f"Error in trading worker: {e}")
                time.sleep(60)
        
        self.logger.info("Trading worker stopped")
    
    def _generate_trading_signals(self):
        """Generate trading signals for all tracked cryptocurrencies"""
        
        new_signals = []
        
        for symbol, crypto in self.cryptocurrencies.items():
            try:
                # Generate different types of signals
                momentum_signal = self.technical_analyzer.analyze_momentum(crypto)
                mean_reversion_signal = self.technical_analyzer.analyze_mean_reversion(crypto)
                dca_signal = self.technical_analyzer.analyze_dca_signal(crypto)
                
                # Only add signals with sufficient strength
                for signal in [momentum_signal, mean_reversion_signal, dca_signal]:
                    if signal.strength >= 0.6:  # Minimum 60% strength
                        new_signals.append(signal)
                
            except Exception as e:
                self.logger.error(f"Error generating signals for {symbol}: {e}")
        
        # Add new signals
        self.trading_signals.extend(new_signals)
        
        if new_signals:
            self.logger.info(f"Generated {len(new_signals)} new trading signals")
    
    def _process_trading_signals(self, portfolio: Portfolio):
        """Process trading signals and execute trades"""
        
        # Get valid signals
        valid_signals = [s for s in self.trading_signals if not s.is_expired and s.strength >= 0.7]
        
        # Sort by strength (highest first)
        valid_signals.sort(key=lambda x: x.strength, reverse=True)
        
        for signal in valid_signals[:self.max_concurrent_trades]:
            try:
                if len(self.active_orders) >= self.max_concurrent_trades:
                    break
                
                crypto = self.cryptocurrencies.get(signal.symbol)
                if not crypto:
                    continue
                
                # Calculate position size
                quantity = self.risk_manager.calculate_position_size(portfolio, signal, crypto.current_price)
                
                if quantity <= 0:
                    continue
                
                # Create order
                order = TradingOrder(
                    symbol=signal.symbol,
                    side=OrderSide.BUY if signal.is_buy_signal else OrderSide.SELL,
                    order_type=OrderType.MARKET,
                    quantity=quantity,
                    strategy=signal.strategy
                )
                
                # Set risk management levels
                if signal.is_buy_signal:
                    order.stop_loss = self.risk_manager.calculate_stop_loss(
                        crypto.current_price, OrderSide.BUY, portfolio.risk_level
                    )
                    order.take_profit = self.risk_manager.calculate_take_profit(
                        crypto.current_price, OrderSide.BUY, portfolio.risk_level
                    )
                
                # Execute order
                if self._execute_order(order, portfolio):
                    # Remove processed signal
                    self.trading_signals.remove(signal)
                
            except Exception as e:
                self.logger.error(f"Error processing signal for {signal.symbol}: {e}")
    
    def _execute_order(self, order: TradingOrder, portfolio: Portfolio) -> bool:
        """Execute a trading order"""
        
        crypto = self.cryptocurrencies.get(order.symbol)
        if not crypto:
            return False
        
        # Simulate order execution (in real implementation, would use exchange API)
        execution_price = crypto.current_price
        
        # Add some slippage simulation
        slippage = random.uniform(-0.001, 0.001)  # ±0.1% slippage
        execution_price *= (1 + slippage)
        
        # Calculate costs
        order.average_fill_price = execution_price
        order.filled_quantity = order.quantity
        order.total_cost = order.quantity * execution_price
        order.net_proceeds = order.total_cost * (1 - order.fee_rate)
        
        # Update portfolio
        if order.side == OrderSide.BUY:
            # Check if we have enough cash
            if portfolio.cash_balance < order.total_cost:
                self.logger.warning(f"Insufficient cash for {order.symbol} buy order")
                return False
            
            portfolio.cash_balance -= order.total_cost
            portfolio.holdings[order.symbol] = portfolio.holdings.get(order.symbol, 0) + order.quantity
        
        else:  # SELL
            # Check if we have enough holdings
            current_holdings = portfolio.holdings.get(order.symbol, 0)
            if current_holdings < order.quantity:
                self.logger.warning(f"Insufficient holdings for {order.symbol} sell order")
                return False
            
            portfolio.holdings[order.symbol] = current_holdings - order.quantity
            portfolio.cash_balance += order.net_proceeds
        
        # Update order status
        order.status = OrderStatus.FILLED
        order.filled_at = datetime.now()
        
        # Move to completed orders
        self.completed_orders.append(order)
        portfolio.add_trade(order)
        
        # Add to active orders for monitoring (for stop loss/take profit)
        self.active_orders.append(order)
        
        self.logger.info(f"Executed {order.side.value} order: {order.quantity:.6f} {order.symbol} at ${execution_price:.2f}")
        return True
    
    def _calculate_trade_pnl(self, order: TradingOrder) -> float:
        """Calculate profit/loss for a completed trade"""
        
        if order.side == OrderSide.BUY:
            # For buy orders, P&L is calculated when we sell
            return -order.total_cost  # Negative because it's a cost
        else:
            # For sell orders, P&L is the proceeds
            return order.net_proceeds
    
    def _cleanup_expired_signals(self):
        """Remove expired trading signals"""
        
        initial_count = len(self.trading_signals)
        self.trading_signals = [s for s in self.trading_signals if not s.is_expired]
        
        removed_count = initial_count - len(self.trading_signals)
        if removed_count > 0:
            self.logger.debug(f"Removed {removed_count} expired trading signals")