"""
Trading Bot Main Module
Entry point for the Binance Futures Trading Bot

Usage:
    python bot.py

Before running:
    1. Copy config.py to config.py (if template exists)
    2. Fill in your API keys
    3. Adjust trading parameters if needed
"""

import sys
import time
import logging
import signal
from datetime import datetime

# Try to import config, use defaults if not available
try:
    import config
    from indicators import TechnicalIndicators, SignalGenerator
    from trader import BinanceTrader, PositionManager
    
    API_KEY = config.API_KEY
    SECRET_KEY = config.SECRET_KEY
    SYMBOL = config.SYMBOL
    LEVERAGE = config.LEVERAGE
    POSITION_SIZE = config.POSITION_SIZE
    TEST_MODE = config.TEST_MODE
    TIMEFRAME = config.TIMEFRAME
    CHECK_INTERVAL = config.CHECK_INTERVAL
    
    # Risk management
    STOP_LOSS_PERCENT = config.STOP_LOSS_PERCENT
    TAKE_PROFIT_PERCENT = config.TAKE_PROFIT_PERCENT
    TRAILING_STOP_PERCENT = config.TRAILING_STOP_PERCENT
    MAX_SLIPPAGE = config.MAX_SLIPPAGE
    
    # Indicator parameters
    INDICATOR_PARAMS = {
        'rsi_period': config.RSI_PERIOD,
        'rsi_oversold': config.RSI_OVERSOLD,
        'rsi_overbought': config.RSI_OVERBOUGHT,
        'macd_fast': config.MACD_FAST,
        'macd_slow': config.MACD_SLOW,
        'macd_signal': config.MACD_SIGNAL,
        'bb_period': config.BB_PERIOD,
        'bb_std': config.BB_STD,
        'ema_fast': config.EMA_FAST,
        'ema_mid': config.EMA_MID,
        'ema_slow': config.EMA_SLOW,
        'stoch_period': config.STOCH_PERIOD,
        'stoch_k': config.STOCH_K,
        'stoch_d': config.STOCH_D,
        'stoch_oversold': config.STOCH_OVERSOLD,
        'stoch_overbought': config.STOCH_OVERBOUGHT,
        'atr_period': config.ATR_PERIOD
    }
    
    LOG_FILE = config.LOG_FILE
    LOG_LEVEL = config.LOG_LEVEL
    
except ImportError:
    print("ERROR: config.py not found!")
    print("Please create config.py with your API keys and settings.")
    sys.exit(1)


class TradingBot:
    """Main trading bot class"""
    
    def __init__(self):
        """Initialize the trading bot"""
        self.running = False
        self.trader = None
        self.position_manager = None
        self.signal_generator = None
        
        # Setup logging
        self._setup_logging()
        
        logger = logging.getLogger(__name__)
        logger.info("="*50)
        logger.info("Binance Futures Trading Bot Starting...")
        logger.info("="*50)
        
        # Check if API keys are configured
        if API_KEY == 'YOUR_API_KEY_HERE' or SECRET_KEY == 'YOUR_SECRET_KEY_HERE':
            logger.error("API keys not configured! Please edit config.py")
            sys.exit(1)
        
        logger.info(f"Mode: {'TESTNET' if TEST_MODE else 'LIVE'}")
        logger.info(f"Symbol: {SYMBOL}")
        logger.info(f"Leverage: {LEVERAGE}x")
        logger.info(f"Position Size: {POSITION_SIZE} USDT")
        logger.info(f"Timeframe: {TIMEFRAME}")
        logger.info(f"Stop Loss: {STOP_LOSS_PERCENT}%")
        logger.info(f"Take Profit: {TAKE_PROFIT_PERCENT}%")
        logger.info(f"Trailing Stop: {TRAILING_STOP_PERCENT}%")
    
    def _setup_logging(self):
        """Setup logging configuration"""
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # File handler
        try:
            file_handler = logging.FileHandler(LOG_FILE)
            file_handler.setFormatter(formatter)
        except Exception:
            file_handler = None
        
        # Root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, LOG_LEVEL, 'INFO'))
        root_logger.addHandler(console_handler)
        if file_handler:
            root_logger.addHandler(file_handler)
    
    def start(self):
        """Start the trading bot"""
        logger = logging.getLogger(__name__)
        
        try:
            # Initialize trader
            self.trader = BinanceTrader(API_KEY, SECRET_KEY, TEST_MODE)
            self.trader.set_symbol(SYMBOL, LEVERAGE)
            
            # Initialize position manager
            config_dict = {
                'symbol': SYMBOL,
                'stop_loss_percent': STOP_LOSS_PERCENT,
                'take_profit_percent': TAKE_PROFIT_PERCENT,
                'trailing_stop_percent': TRAILING_STOP_PERCENT
            }
            self.position_manager = PositionManager(self.trader, config_dict)
            
            # Test connection
            balance = self.trader.get_balance()
            logger.info(f"USDT Balance: {balance:.2f}")
            
            # Get market status
            market = self.trader.get_market_status(SYMBOL)
            logger.info(f"Current Price: {market.get('last', 'N/A')}")
            logger.info(f"24h Change: {market.get('change_24h', 'N/A')}%")
            
            self.running = True
            logger.info("Bot started successfully!")
            logger.info("="*50)
            
            # Main trading loop
            self._trading_loop()
            
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            self.stop()
        except Exception as e:
            logger.error(f"Error starting bot: {e}", exc_info=True)
            self.stop()
    
    def _trading_loop(self):
        """Main trading loop"""
        logger = logging.getLogger(__name__)
        loop_count = 0
        
        while self.running:
            try:
                loop_count += 1
                logger.info(f"\n--- Loop #{loop_count} ---")
                
                # Fetch latest data
                df = self.trader.fetch_ohlcv(SYMBOL, TIMEFRAME, limit=100)
                
                # Calculate indicators
                indicators = TechnicalIndicators(df)
                self.signal_generator = SignalGenerator(indicators, INDICATOR_PARAMS)
                
                # Get indicators summary
                summary = self.signal_generator.get_indicators_summary()
                logger.info(f"Price: {summary['price']:.5f}")
                logger.info(f"RSI: {summary['rsi']:.2f}")
                logger.info(f"MACD: {summary['macd']:.5f} | Signal: {summary['macd_signal']:.5f}")
                logger.info(f"EMA {INDICATOR_PARAMS['ema_fast']}: {summary['ema_fast']:.5f} | EMA {INDICATOR_PARAMS['ema_mid']}: {summary['ema_mid']:.5f}")
                logger.info(f"Stochastic: {summary['stoch_k']:.1f}/{summary['stoch_d']:.1f}")
                logger.info(f"ATR: {summary['atr']:.5f}")
                logger.info(f"VWAP: {summary['vwap']:.5f}")
                
                # Update position state
                self.position_manager.update_position_state()
                
                if self.position_manager.current_position:
                    # We have a position - check if we should close
                    position = self.position_manager.current_position
                    logger.info(f"Position: {position['side'].upper()} | Entry: {position['entry_price']:.5f} | PnL: {position['unrealized_pnl']:.2f}")
                    
                    should_close, reason = self.position_manager.should_close_position(self.signal_generator)
                    
                    if should_close:
                        logger.warning(f"CLOSE SIGNAL: {reason}")
                        if self.trader.close_position(SYMBOL):
                            logger.info("Position closed successfully!")
                            self.position_manager.reset_position()
                    else:
                        logger.info(f"Holding position - {reason}")
                        
                else:
                    # No position - check for entry signals
                    logger.info("No open position")
                    
                    # Check LONG signal
                    long_signal, long_reason = self.signal_generator.get_long_signal()
                    if long_signal:
                        logger.info(f"LONG SIGNAL: {long_reason}")
                        try:
                            order = self.trader.open_long(
                                SYMBOL,
                                POSITION_SIZE,
                                STOP_LOSS_PERCENT,
                                TAKE_PROFIT_PERCENT
                            )
                            logger.info(f"LONG position opened! Order ID: {order['order_id']}")
                        except Exception as e:
                            logger.error(f"Failed to open LONG: {e}")
                    
                    # Check SHORT signal
                    short_signal, short_reason = self.signal_generator.get_short_signal()
                    if short_signal:
                        logger.info(f"SHORT SIGNAL: {short_reason}")
                        try:
                            order = self.trader.open_short(
                                SYMBOL,
                                POSITION_SIZE,
                                STOP_LOSS_PERCENT,
                                TAKE_PROFIT_PERCENT
                            )
                            logger.info(f"SHORT position opened! Order ID: {order['order_id']}")
                        except Exception as e:
                            logger.error(f"Failed to open SHORT: {e}")
                    
                    if not long_signal and not short_signal:
                        logger.info("No entry signal")
                
                # Check interval
                logger.info(f"Next check in {CHECK_INTERVAL} seconds...")
                time.sleep(CHECK_INTERVAL)
                
            except KeyboardInterrupt:
                logger.info("Keyboard interrupt in loop")
                break
            except Exception as e:
                logger.error(f"Error in trading loop: {e}", exc_info=True)
                logger.info(f"Retrying in {CHECK_INTERVAL} seconds...")
                time.sleep(CHECK_INTERVAL)
        
        self.stop()
    
    def stop(self):
        """Stop the trading bot"""
        logger = logging.getLogger(__name__)
        
        if self.running:
            self.running = False
            logger.info("Stopping bot...")
            
            # Close any open position
            if self.trader:
                try:
                    self.trader.close_position(SYMBOL)
                except Exception as e:
                    logger.error(f"Error closing position: {e}")
            
            logger.info("Bot stopped!")
            logger.info("="*50)
    
    def signal_handler(self, signum, frame):
        """Handle termination signals"""
        logger = logging.getLogger(__name__)
        logger.info(f"Received signal {signum}")
        self.stop()
        sys.exit(0)


def main():
    """Main entry point"""
    # Create bot instance
    bot = TradingBot()
    
    # Register signal handlers
    signal.signal(signal.SIGINT, bot.signal_handler)
    signal.signal(signal.SIGTERM, bot.signal_handler)
    
    # Start bot
    bot.start()


if __name__ == "__main__":
    main()
