"""
Technical Indicators Calculator for Trading Bot
Calculates RSI, MACD, Bollinger Bands, EMA, Stochastic, ATR, VWAP
"""

import pandas as pd
import numpy as np


class TechnicalIndicators:
    """Calculate technical indicators for market analysis"""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV data
        
        Args:
            df: DataFrame with columns ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        """
        self.df = df.copy()
        self.close = df['close'].values
        self.high = df['high'].values
        self.low = df['low'].values
        self.volume = df['volume'].values
    
    def calculate_rsi(self, period: int = 14) -> np.ndarray:
        """Calculate RSI (Relative Strength Index)"""
        delta = np.diff(self.close)
        delta = np.insert(delta, 0, 0)
        
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = self._smoothed_mean(gain, period)
        avg_loss = self._smoothed_mean(loss, period)
        
        rs = np.where(avg_loss != 0, avg_gain / avg_loss, 0)
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def _smoothed_mean(self, data: np.ndarray, period: int) -> np.ndarray:
        """Calculate smoothed moving average (Wilder's smoothing)"""
        result = np.zeros_like(data, dtype=float)
        result[0] = np.mean(data[:period])
        
        alpha = 1 / period
        for i in range(1, len(data)):
            result[i] = alpha * data[i] + (1 - alpha) * result[i-1]
        
        return result
    
    def calculate_macd(self, fast: int = 12, slow: int = 26, signal: int = 9):
        """
        Calculate MACD (Moving Average Convergence Divergence)
        
        Returns:
            tuple: (macd_line, signal_line, histogram)
        """
        ema_fast = self._ema(self.close, fast)
        ema_slow = self._ema(self.close, slow)
        
        macd_line = ema_fast - ema_slow
        signal_line = self._ema(macd_line, signal)
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def _ema(self, data: np.ndarray, period: int) -> np.ndarray:
        """Calculate Exponential Moving Average"""
        ema = np.zeros_like(data, dtype=float)
        ema[0] = data[0]
        
        multiplier = 2 / (period + 1)
        for i in range(1, len(data)):
            ema[i] = (data[i] - ema[i-1]) * multiplier + ema[i-1]
        
        return ema
    
    def calculate_bollinger_bands(self, period: int = 20, std_dev: int = 2):
        """
        Calculate Bollinger Bands
        
        Returns:
            tuple: (upper_band, middle_band, lower_band)
        """
        middle_band = self._sma(self.close, period)
        
        std = np.zeros_like(self.close, dtype=float)
        for i in range(period - 1, len(self.close)):
            std[i] = np.std(self.close[i - period + 1:i + 1])
        
        upper_band = middle_band + (std_dev * std)
        lower_band = middle_band - (std_dev * std)
        
        return upper_band, middle_band, lower_band
    
    def _sma(self, data: np.ndarray, period: int) -> np.ndarray:
        """Calculate Simple Moving Average"""
        sma = np.zeros_like(data, dtype=float)
        for i in range(period - 1, len(data)):
            sma[i] = np.mean(data[i - period + 1:i + 1])
        return sma
    
    def calculate_ema(self, period: int) -> np.ndarray:
        """Calculate EMA for any period"""
        return self._ema(self.close, period)
    
    def calculate_stochastic(self, period: int = 14, k_period: int = 3, d_period: int = 3):
        """
        Calculate Stochastic Oscillator
        
        Returns:
            tuple: (k_line, d_line)
        """
        k_line = np.zeros_like(self.close, dtype=float)
        
        for i in range(period - 1, len(self.close)):
            lowest_low = np.min(self.low[i - period + 1:i + 1])
            highest_high = np.max(self.high[i - period + 1:i + 1])
            
            if highest_high != lowest_low:
                k_line[i] = 100 * (self.close[i] - lowest_low) / (highest_high - lowest_low)
            else:
                k_line[i] = 50
        
        # Smooth K line
        k_smooth = np.zeros_like(k_line, dtype=float)
        for i in range(len(k_line)):
            start = max(0, i - k_period + 1)
            k_smooth[i] = np.mean(k_line[start:i + 1])
        
        # Calculate D line (SMA of K)
        d_line = self._sma(k_smooth, d_period)
        
        return k_smooth, d_line
    
    def calculate_atr(self, period: int = 14) -> np.ndarray:
        """Calculate ATR (Average True Range)"""
        high = self.high
        low = self.low
        close = self.close
        
        tr = np.zeros_like(high, dtype=float)
        tr[0] = high[0] - low[0]
        
        for i in range(1, len(high)):
            tr[i] = max(
                high[i] - low[i],
                abs(high[i] - close[i - 1]),
                abs(low[i] - close[i - 1])
            )
        
        # Smooth ATR
        atr = np.zeros_like(tr, dtype=float)
        atr[period - 1] = np.mean(tr[:period])
        
        for i in range(period, len(tr)):
            atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period
        
        return atr
    
    def calculate_vwap(self) -> np.ndarray:
        """Calculate VWAP (Volume Weighted Average Price)"""
        typical_price = (self.high + self.low + self.close) / 3
        vwap = np.zeros_like(typical_price, dtype=float)
        
        cumulative_tpv = 0
        cumulative_volume = 0
        
        for i in range(len(typical_price)):
            cumulative_tpv += typical_price[i] * self.volume[i]
            cumulative_volume += self.volume[i]
            
            if cumulative_volume != 0:
                vwap[i] = cumulative_tpv / cumulative_volume
        
        return vwap
    
    def calculate_volume_ma(self, period: int = 20) -> np.ndarray:
        """Calculate Volume Moving Average"""
        return self._sma(self.volume, period)


class SignalGenerator:
    """Generate trading signals based on indicators"""
    
    def __init__(self, indicators: TechnicalIndicators, params: dict):
        """
        Initialize with indicators and parameters
        
        Args:
            indicators: TechnicalIndicators instance
            params: Dictionary with indicator parameters
        """
        self.ind = indicators
        self.p = params
    
    def get_long_signal(self) -> tuple:
        """
        Check for LONG entry signal
        
        Returns:
            tuple: (signal: bool, reason: str)
        """
        rsi = self.ind.calculate_rsi(self.p.get('rsi_period', 14))
        macd, signal, hist = self.ind.calculate_macd(
            self.p.get('macd_fast', 12),
            self.p.get('macd_slow', 26),
            self.p.get('macd_signal', 9)
        )
        
        ema_fast = self.ind.calculate_ema(self.p.get('ema_fast', 9))
        ema_mid = self.ind.calculate_ema(self.p.get('ema_mid', 21))
        vwap = self.ind.calculate_vwap()
        
        current_price = self.ind.close[-1]
        
        reasons = []
        
        # RSI oversold
        if rsi[-1] < self.p.get('rsi_oversold', 35):
            reasons.append(f"RSI={rsi[-1]:.1f}<{self.p.get('rsi_oversold', 35)}")
        
        # MACD crossover up
        if len(macd) >= 2 and macd[-1] > signal[-1] and macd[-2] <= signal[-2]:
            reasons.append("MACD cross up")
        
        # EMA trend
        if ema_fast[-1] > ema_mid[-1]:
            reasons.append(f"EMA{self.p.get('ema_fast', 9)}>{ema_mid[-1]:.5f}>EMA{self.p.get('ema_mid', 21)}")
        
        # Price above VWAP
        if current_price > vwap[-1]:
            reasons.append(f"Price>{vwap[-1]:.5f}(VWAP)")
        
        # Need at least 2 conditions
        if len(reasons) >= 2:
            return True, "; ".join(reasons)
        
        return False, "No signal"
    
    def get_short_signal(self) -> tuple:
        """
        Check for SHORT entry signal
        
        Returns:
            tuple: (signal: bool, reason: str)
        """
        rsi = self.ind.calculate_rsi(self.p.get('rsi_period', 14))
        macd, signal, hist = self.ind.calculate_macd(
            self.p.get('macd_fast', 12),
            self.p.get('macd_slow', 26),
            self.p.get('macd_signal', 9)
        )
        
        ema_fast = self.ind.calculate_ema(self.p.get('ema_fast', 9))
        ema_mid = self.ind.calculate_ema(self.p.get('ema_mid', 21))
        vwap = self.ind.calculate_vwap()
        
        current_price = self.ind.close[-1]
        
        reasons = []
        
        # RSI overbought
        if rsi[-1] > self.p.get('rsi_overbought', 65):
            reasons.append(f"RSI={rsi[-1]:.1f}>{self.p.get('rsi_overbought', 65)}")
        
        # MACD crossover down
        if len(macd) >= 2 and macd[-1] < signal[-1] and macd[-2] >= signal[-2]:
            reasons.append("MACD cross down")
        
        # EMA trend
        if ema_fast[-1] < ema_mid[-1]:
            reasons.append(f"EMA{self.p.get('ema_fast', 9)}<{ema_mid[-1]:.5f}<EMA{self.p.get('ema_mid', 21)}")
        
        # Price below VWAP
        if current_price < vwap[-1]:
            reasons.append(f"Price<{vwap[-1]:.5f}(VWAP)")
        
        # Need at least 2 conditions
        if len(reasons) >= 2:
            return True, "; ".join(reasons)
        
        return False, "No signal"
    
    def get_close_long_signal(self) -> tuple:
        """
        Check for LONG close signal (trend reversal)
        
        Returns:
            tuple: (signal: bool, reason: str)
        """
        rsi = self.ind.calculate_rsi(self.p.get('rsi_period', 14))
        macd, signal, hist = self.ind.calculate_macd(
            self.p.get('macd_fast', 12),
            self.p.get('macd_slow', 26),
            self.p.get('macd_signal', 9)
        )
        
        k, d = self.ind.calculate_stochastic(
            self.p.get('stoch_period', 14),
            self.p.get('stoch_k', 3),
            self.p.get('stoch_d', 3)
        )
        
        reasons = []
        
        # RSI overbought
        if rsi[-1] > self.p.get('rsi_overbought', 65):
            reasons.append(f"RSI={rsi[-1]:.1f}>{self.p.get('rsi_overbought', 65)}")
        
        # MACD cross down
        if len(macd) >= 2 and macd[-1] < signal[-1] and macd[-2] >= signal[-2]:
            reasons.append("MACD cross down")
        
        # Stochastic overbought
        if k[-1] > self.p.get('stoch_overbought', 80):
            reasons.append(f"Stoch={k[-1]:.1f}>80")
        
        # Need at least 2 conditions
        if len(reasons) >= 2:
            return True, "; ".join(reasons)
        
        return False, "No close signal"
    
    def get_close_short_signal(self) -> tuple:
        """
        Check for SHORT close signal (trend reversal)
        
        Returns:
            tuple: (signal: bool, reason: str)
        """
        rsi = self.ind.calculate_rsi(self.p.get('rsi_period', 14))
        macd, signal, hist = self.ind.calculate_macd(
            self.p.get('macd_fast', 12),
            self.p.get('macd_slow', 26),
            self.p.get('macd_signal', 9)
        )
        
        k, d = self.ind.calculate_stochastic(
            self.p.get('stoch_period', 14),
            self.p.get('stoch_k', 3),
            self.p.get('stoch_d', 3)
        )
        
        reasons = []
        
        # RSI oversold
        if rsi[-1] < self.p.get('rsi_oversold', 35):
            reasons.append(f"RSI={rsi[-1]:.1f}<{self.p.get('rsi_oversold', 35)}")
        
        # MACD cross up
        if len(macd) >= 2 and macd[-1] > signal[-1] and macd[-2] <= signal[-2]:
            reasons.append("MACD cross up")
        
        # Stochastic oversold
        if k[-1] < self.p.get('stoch_oversold', 20):
            reasons.append(f"Stoch={k[-1]:.1f}<20")
        
        # Need at least 2 conditions
        if len(reasons) >= 2:
            return True, "; ".join(reasons)
        
        return False, "No close signal"
    
    def get_indicators_summary(self) -> dict:
        """Get current values of all indicators"""
        rsi = self.ind.calculate_rsi(self.p.get('rsi_period', 14))
        macd, signal, hist = self.ind.calculate_macd(
            self.p.get('macd_fast', 12),
            self.p.get('macd_slow', 26),
            self.p.get('macd_signal', 9)
        )
        ema_fast = self.ind.calculate_ema(self.p.get('ema_fast', 9))
        ema_mid = self.ind.calculate_ema(self.p.get('ema_mid', 21))
        k, d = self.ind.calculate_stochastic(
            self.p.get('stoch_period', 14),
            self.p.get('stoch_k', 3),
            self.p.get('stoch_d', 3)
        )
        atr = self.ind.calculate_atr(self.p.get('atr_period', 14))
        vwap = self.ind.calculate_vwap()
        
        return {
            'price': self.ind.close[-1],
            'rsi': rsi[-1],
            'macd': macd[-1],
            'macd_signal': signal[-1],
            'macd_hist': hist[-1],
            'ema_fast': ema_fast[-1],
            'ema_mid': ema_mid[-1],
            'stoch_k': k[-1],
            'stoch_d': d[-1],
            'atr': atr[-1],
            'vwap': vwap[-1],
            'volume': self.ind.volume[-1]
        }
