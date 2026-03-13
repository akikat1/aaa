"""
Trader Module - Handles Binance connection, order execution, and position management
"""

import ccxt
import pandas as pd
import time
import logging
from typing import Optional, Dict, Any, tuple

logger = logging.getLogger(__name__)


class BinanceTrader:
    """Handles all trading operations with Binance Futures"""
    
    def __init__(self, api_key: str, secret_key: str, test_mode: bool = True):
        """
        Initialize trader with API credentials
        
        Args:
            api_key: Binance API key
            secret_key: Binance API secret
            test_mode: True for testnet, False for live trading
        """
        self.test_mode = test_mode
        
        # Initialize ccxt exchange
        if test_mode:
            self.exchange = ccxt.binance({
                'apiKey': api_key,
                'secret': secret_key,
                'enableRateLimit': True,
                'options': {
                    'defaultType': 'future',
                    'testnet': True
                }
            })
            logger.info("Connected to Binance TESTNET")
        else:
            self.exchange = ccxt.binance({
                'apiKey': api_key,
                'secret': secret_key,
                'enableRateLimit': True,
                'options': {
                    'defaultType': 'future'
                }
            })
            logger.info("Connected to Binance LIVE")
        
        self.symbol = None
        self.leverage = None
    
    def set_symbol(self, symbol: str, leverage: int):
        """
        Set trading symbol and leverage
        
        Args:
            symbol: Trading pair (e.g., 'TRX/USDT:USDT')
            leverage: Leverage level
        """
        self.symbol = symbol
        self.leverage = leverage
        
        # Set leverage
        try:
            self.exchange.set_leverage(leverage, symbol)
            logger.info(f"Leverage set to {leverage}x for {symbol}")
        except Exception as e:
            logger.warning(f"Could not set leverage: {e}")
    
    def fetch_ohlcv(self, symbol: str, timeframe: str = '15m', limit: int = 100) -> pd.DataFrame:
        """
        Fetch OHLCV data
        
        Args:
            symbol: Trading pair
            timeframe: Timeframe (1m, 5m, 15m, 1h, etc.)
            limit: Number of candles to fetch
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            
            df = pd.DataFrame(ohlcv, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume'
            ])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching OHLCV: {e}")
            raise
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price for symbol"""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker['last']
        except Exception as e:
            logger.error(f"Error fetching price: {e}")
            raise
    
    def get_balance(self) -> float:
        """Get USDT balance"""
        try:
            balance = self.exchange.fetch_balance()
            return float(balance['USDT']['free'])
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            return 0.0
    
    def get_position(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current position info
        
        Returns:
            Dictionary with position info or None if no position
        """
        try:
            positions = self.exchange.fetch_positions([symbol])
            
            for pos in positions:
                if pos['symbol'] == symbol and float(pos['contracts']) > 0:
                    return {
                        'side': pos['side'],  # 'long' or 'short'
                        'contracts': float(pos['contracts']),
                        'entry_price': float(pos['entryPrice']),
                        'unrealized_pnl': float(pos['unrealizedPnl']),
                        'leverage': float(pos['leverage']),
                        'margin': float(pos['margin'])
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching position: {e}")
            return None
    
    def open_long(self, symbol: str, amount: float, stop_loss_pct: float = None, 
                  take_profit_pct: float = None) -> Dict[str, Any]:
        """
        Open LONG position
        
        Args:
            symbol: Trading pair
            amount: Position size in USDT
            stop_loss_pct: Stop loss percentage
            take_profit_pct: Take profit percentage
            
        Returns:
            Order info
        """
        current_price = self.get_current_price(symbol)
        
        # Calculate stop loss and take profit prices
        sl_price = None
        tp_price = None
        
        if stop_loss_pct:
            sl_price = current_price * (1 - stop_loss_pct / 100)
        
        if take_profit_pct:
            tp_price = current_price * (1 + take_profit_pct / 100)
        
        try:
            # Open position with MARKET order
            order = self.exchange.create_market_order(
                symbol,
                'buy',  # Buy = Long
                amount,
                params={
                    'reduceOnly': False
                }
            )
            
            logger.info(f"Opened LONG position: {amount} {symbol} at market price")
            
            # Set stop loss and take profit
            if sl_price or tp_price:
                self._set_stop_take_orders(symbol, 'sell', sl_price, tp_price)
            
            return {
                'order_id': order['id'],
                'side': 'long',
                'amount': amount,
                'entry_price': current_price,
                'stop_loss': sl_price,
                'take_profit': tp_price
            }
            
        except Exception as e:
            logger.error(f"Error opening long: {e}")
            raise
    
    def open_short(self, symbol: str, amount: float, stop_loss_pct: float = None,
                   take_profit_pct: float = None) -> Dict[str, Any]:
        """
        Open SHORT position
        
        Args:
            symbol: Trading pair
            amount: Position size in USDT
            stop_loss_pct: Stop loss percentage
            take_profit_pct: Take profit percentage
            
        Returns:
            Order info
        """
        current_price = self.get_current_price(symbol)
        
        # Calculate stop loss and take profit prices
        sl_price = None
        tp_price = None
        
        if stop_loss_pct:
            sl_price = current_price * (1 + stop_loss_pct / 100)
        
        if take_profit_pct:
            tp_price = current_price * (1 - take_profit_pct / 100)
        
        try:
            # Open position with MARKET order
            order = self.exchange.create_market_order(
                symbol,
                'sell',  # Sell = Short
                amount,
                params={
                    'reduceOnly': False
                }
            )
            
            logger.info(f"Opened SHORT position: {amount} {symbol} at market price")
            
            # Set stop loss and take profit
            if sl_price or tp_price:
                self._set_stop_take_orders(symbol, 'buy', sl_price, tp_price)
            
            return {
                'order_id': order['id'],
                'side': 'short',
                'amount': amount,
                'entry_price': current_price,
                'stop_loss': sl_price,
                'take_profit': tp_price
            }
            
        except Exception as e:
            logger.error(f"Error opening short: {e}")
            raise
    
    def _set_stop_take_orders(self, symbol: str, side: str, stop_price: float = None, 
                              take_price: float = None):
        """Set stop loss and take profit orders"""
        
        # Stop Loss
        if stop_price:
            try:
                self.exchange.create_order(
                    symbol,
                    'stop_market',  # or 'stop' for some exchanges
                    side,
                    0,  # Use entire position
                    None,  # Market price
                    params={
                        'stopPrice': stop_price,
                        'closePosition': True
                    }
                )
                logger.info(f"Stop Loss set at {stop_price}")
            except Exception as e:
                logger.warning(f"Could not set stop loss: {e}")
        
        # Take Profit
        if take_price:
            try:
                self.exchange.create_order(
                    symbol,
                    'take_profit_market',
                    side,
                    0,
                    None,
                    params={
                        'stopPrice': take_price,
                        'closePosition': True
                    }
                )
                logger.info(f"Take Profit set at {take_price}")
            except Exception as e:
                logger.warning(f"Could not set take profit: {e}")
    
    def close_position(self, symbol: str) -> bool:
        """
        Close current position
        
        Args:
            symbol: Trading pair
            
        Returns:
            True if closed successfully
        """
        try:
            position = self.get_position(symbol)
            
            if not position:
                logger.info("No open position to close")
                return True
            
            # Close the position
            if position['side'] == 'long':
                self.exchange.create_market_order(
                    symbol,
                    'sell',
                    position['contracts'],
                    params={'reduceOnly': True}
                )
            else:
                self.exchange.create_market_order(
                    symbol,
                    'buy',
                    position['contracts'],
                    params={'reduceOnly': True}
                )
            
            logger.info(f"Closed {position['side']} position")
            return True
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return False
    
    def close_all_orders(self, symbol: str):
        """Cancel all open orders for symbol"""
        try:
            orders = self.exchange.fetch_open_orders(symbol)
            for order in orders:
                self.exchange.cancel_order(order['id'], symbol)
            logger.info(f"Cancelled {len(orders)} open orders")
        except Exception as e:
            logger.warning(f"Could not cancel orders: {e}")
    
    def get_market_status(self, symbol: str) -> Dict[str, Any]:
        """Get market status including 24h change"""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return {
                'last': ticker['last'],
                'high': ticker['high'],
                'low': ticker['low'],
                'volume': ticker['quoteVolume'],
                'change_24h': ticker.get('percentage', 0)
            }
        except Exception as e:
            logger.error(f"Error fetching market status: {e}")
            return {}


class PositionManager:
    """Manages position state and risk management"""
    
    def __init__(self, trader: BinanceTrader, config: dict):
        """
        Initialize position manager
        
        Args:
            trader: BinanceTrader instance
            config: Configuration dictionary
        """
        self.trader = trader
        self.config = config
        self.symbol = config.get('symbol', 'TRX/USDT:USDT')
        
        # Risk management settings
        self.stop_loss_pct = config.get('stop_loss_percent', 2.0)
        self.take_profit_pct = config.get('take_profit_percent', 4.0)
        self.trailing_stop_pct = config.get('trailing_stop_percent', 1.5)
        
        # Position state
        self.current_position = None
        self.entry_price = None
        self.highest_price = None  # For trailing stop (long)
        self.lowest_price = None  # For trailing stop (short)
    
    def update_position_state(self):
        """Update position state from exchange"""
        position = self.trader.get_position(self.symbol)
        
        if position:
            self.current_position = position
            self.entry_price = position['entry_price']
            
            if position['side'] == 'long':
                if self.highest_price is None:
                    self.highest_price = self.entry_price
                else:
                    self.highest_price = max(self.highest_price, self.trader.get_current_price(self.symbol))
            else:
                if self.lowest_price is None:
                    self.lowest_price = self.entry_price
                else:
                    self.lowest_price = min(self.lowest_price, self.trader.get_current_price(self.symbol))
        else:
            self.reset_position()
    
    def reset_position(self):
        """Reset position state"""
        self.current_position = None
        self.entry_price = None
        self.highest_price = None
        self.lowest_price = None
    
    def check_stop_loss(self) -> bool:
        """Check if stop loss is triggered"""
        if not self.current_position or not self.entry_price:
            return False
        
        current_price = self.trader.get_current_price(self.symbol)
        
        if self.current_position['side'] == 'long':
            loss_pct = (self.entry_price - current_price) / self.entry_price * 100
            return loss_pct >= self.stop_loss_pct
        else:
            loss_pct = (current_price - self.entry_price) / self.entry_price * 100
            return loss_pct >= self.stop_loss_pct
    
    def check_take_profit(self) -> bool:
        """Check if take profit is triggered"""
        if not self.current_position or not self.entry_price:
            return False
        
        current_price = self.trader.get_current_price(self.symbol)
        
        if self.current_position['side'] == 'long':
            profit_pct = (current_price - self.entry_price) / self.entry_price * 100
            return profit_pct >= self.take_profit_pct
        else:
            profit_pct = (self.entry_price - current_price) / self.entry_price * 100
            return profit_pct >= self.take_profit_pct
    
    def check_trailing_stop(self) -> bool:
        """Check if trailing stop is triggered"""
        if not self.current_position or not self.entry_price:
            return False
        
        current_price = self.trader.get_current_price(self.symbol)
        
        if self.current_position['side'] == 'long':
            if self.highest_price:
                drop_pct = (self.highest_price - current_price) / self.highest_price * 100
                return drop_pct >= self.trailing_stop_pct
        else:
            if self.lowest_price:
                rise_pct = (current_price - self.lowest_price) / self.lowest_price * 100
                return rise_pct >= self.trailing_stop_pct
        
        return False
    
    def should_close_position(self, signal_generator) -> tuple:
        """
        Check if position should be closed based on signals
        
        Args:
            signal_generator: SignalGenerator instance
            
        Returns:
            tuple: (should_close: bool, reason: str)
        """
        if not self.current_position:
            return False, "No position"
        
        # Check risk management first
        if self.check_stop_loss():
            return True, "Stop Loss triggered"
        
        if self.check_take_profit():
            return True, "Take Profit triggered"
        
        if self.check_trailing_stop():
            return True, "Trailing Stop triggered"
        
        # Check technical signals
        if self.current_position['side'] == 'long':
            close_signal, reason = signal_generator.get_close_long_signal()
            if close_signal:
                return True, f"Close signal: {reason}"
        else:
            close_signal, reason = signal_generator.get_close_short_signal()
            if close_signal:
                return True, f"Close signal: {reason}"
        
        return False, "Hold position"
