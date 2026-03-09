# -*- coding: utf-8 -*-
"""
Refactored market analysis module.
All functions return structured data instead of printing.
Plotly figures are returned as JSON for web rendering.
"""

import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from scipy import stats as sp_stats
from scipy.stats import norm as scipy_norm, probplot
from datetime import datetime, timedelta
import warnings
import json

warnings.filterwarnings('ignore')


def fetch_stock_data(ticker, period='2y'):
    """Fetch stock data from Yahoo Finance."""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        if df.empty:
            return None, None
        info = {}
        try:
            raw_info = stock.info
            info = {
                'name': raw_info.get('shortName', raw_info.get('longName', ticker)),
                'sector': raw_info.get('sector', 'N/A'),
                'industry': raw_info.get('industry', 'N/A'),
                'currency': raw_info.get('currency', 'USD'),
                'exchange': raw_info.get('exchange', 'N/A'),
                'marketCap': raw_info.get('marketCap', None),
                'currentPrice': raw_info.get('currentPrice', raw_info.get('regularMarketPrice', None)),
            }
        except Exception:
            info = {'name': ticker}
        return df, info
    except Exception as e:
        return None, None


def calculate_returns(data):
    """Calculate daily and log returns."""
    df = data.copy()
    df['Daily_Return'] = df['Close'].pct_change()
    df['Log_Return'] = np.log(df['Close'] / df['Close'].shift(1))
    df = df.dropna()
    return df


def calculate_descriptive_stats(data):
    """Calculate comprehensive descriptive statistics."""
    returns = data['Daily_Return'].dropna()
    stats_dict = {
        'Count': int(len(returns)),
        'Mean': float(returns.mean()),
        'Median': float(returns.median()),
        'Std Dev': float(returns.std()),
        'Variance': float(returns.var()),
        'Skewness': float(returns.skew()),
        'Kurtosis': float(returns.kurtosis()),
        'Min': float(returns.min()),
        'Max': float(returns.max()),
        'Range': float(returns.max() - returns.min()),
        '25th Percentile': float(returns.quantile(0.25)),
        '75th Percentile': float(returns.quantile(0.75)),
    }
    return stats_dict


def calculate_sharpe_ratio(data, risk_free_rate=0.04):
    """Calculate Sharpe ratio."""
    returns = data['Daily_Return'].dropna()
    annual_return = returns.mean() * 252
    annual_volatility = returns.std() * np.sqrt(252)
    if annual_volatility == 0:
        return 0.0
    sharpe = (annual_return - risk_free_rate) / annual_volatility
    return float(sharpe)


def calculate_sortino_ratio(data, risk_free_rate=0.04, target_return=0):
    """Calculate Sortino ratio."""
    returns = data['Daily_Return'].dropna()
    annual_return = returns.mean() * 252
    daily_target = target_return / 252
    downside_returns = returns[returns < daily_target]
    if len(downside_returns) == 0:
        return 0.0
    downside_deviation = downside_returns.std() * np.sqrt(252)
    if downside_deviation == 0:
        return 0.0
    sortino = (annual_return - risk_free_rate) / downside_deviation
    return float(sortino)


def calculate_var(data, confidence_levels=[0.95, 0.99]):
    """Calculate Value at Risk using multiple methods."""
    returns = data['Daily_Return'].dropna()
    var_results = {}
    for conf in confidence_levels:
        var_historical = returns.quantile(1 - conf)
        mu = returns.mean()
        sigma = returns.std()
        var_parametric = sp_stats.norm.ppf(1 - conf, mu, sigma)

        z_score = sp_stats.norm.ppf(1 - conf)
        s = returns.skew()
        k = returns.kurtosis()
        z_cf = (z_score + (z_score**2 - 1) * s / 6 +
                (z_score**3 - 3 * z_score) * k / 24 -
                (2 * z_score**3 - 5 * z_score) * s**2 / 36)
        var_cornish_fisher = mu + sigma * z_cf

        var_results[f'VaR_{int(conf*100)}'] = {
            'Historical': float(var_historical),
            'Parametric': float(var_parametric),
            'Cornish-Fisher': float(var_cornish_fisher)
        }
    return var_results


def calculate_cvar(data, confidence_levels=[0.95, 0.99]):
    """Calculate Conditional VaR / Expected Shortfall."""
    returns = data['Daily_Return'].dropna()
    cvar_results = {}
    for conf in confidence_levels:
        var = returns.quantile(1 - conf)
        cvar = returns[returns < var].mean()
        cvar_results[f'CVaR_{int(conf*100)}'] = float(cvar) if not np.isnan(cvar) else 0.0
    return cvar_results


def calculate_max_drawdown(data):
    """Calculate maximum drawdown."""
    cumulative_returns = (1 + data['Daily_Return']).cumprod()
    running_max = cumulative_returns.cummax()
    drawdown = (cumulative_returns - running_max) / running_max

    max_dd = drawdown.min()
    max_dd_end = drawdown.idxmin()
    max_dd_start = cumulative_returns[:max_dd_end].idxmax()
    duration = (max_dd_end - max_dd_start).days

    data['Drawdown'] = drawdown

    return float(max_dd), str(max_dd_start.date()), str(max_dd_end.date()), duration


def calculate_rolling_statistics(data, windows=[30, 90]):
    """Calculate rolling statistics."""
    for window in windows:
        data[f'Rolling_Mean_{window}D'] = data['Daily_Return'].rolling(window=window).mean()
        data[f'Rolling_Vol_{window}D'] = data['Daily_Return'].rolling(window=window).std() * np.sqrt(252)

        risk_free_daily = 0.04 / 252
        excess_returns = data['Daily_Return'] - risk_free_daily
        data[f'Rolling_Sharpe_{window}D'] = (
            excess_returns.rolling(window=window).mean() * 252 /
            (data['Daily_Return'].rolling(window=window).std() * np.sqrt(252))
        )
        data[f'Rolling_Max_{window}D'] = data['Close'].rolling(window=window).max()
        data[f'Rolling_Min_{window}D'] = data['Close'].rolling(window=window).min()
    return data


def test_normality(data):
    """Perform normality tests."""
    returns = data['Daily_Return'].dropna()
    jb_stat, jb_pvalue = sp_stats.jarque_bera(returns)
    result = {
        'jarque_bera': {'statistic': float(jb_stat), 'p_value': float(jb_pvalue),
                        'normal': bool(jb_pvalue >= 0.05)},
    }
    if len(returns) <= 5000:
        sw_stat, sw_pvalue = sp_stats.shapiro(returns)
        result['shapiro_wilk'] = {'statistic': float(sw_stat), 'p_value': float(sw_pvalue),
                                  'normal': bool(sw_pvalue >= 0.05)}
    return result


def calculate_bollinger_bands(data, window=20):
    """Calculate Bollinger Bands."""
    data['SMA'] = data['Close'].rolling(window=window).mean()
    data['BB_Upper'] = data['SMA'] + (data['Close'].rolling(window=window).std() * 2)
    data['BB_Lower'] = data['SMA'] - (data['Close'].rolling(window=window).std() * 2)
    return data


# ─── Chart Generators (return Plotly JSON) ───────────────────────────────

# Shared layout settings for all charts
_CHART_LAYOUT = dict(
    template='plotly_dark',
    hovermode='x unified',
    height=420,
    margin=dict(l=50, r=30, t=50, b=40),
    paper_bgcolor='rgba(17, 24, 39, 0.85)',
    plot_bgcolor='rgba(17, 24, 39, 0.6)',
    font=dict(color='#e2e8f0', size=13),
    legend=dict(
        font=dict(color='#f1f5f9', size=12),
        bgcolor='rgba(30, 41, 59, 0.8)',
        bordercolor='rgba(99, 102, 241, 0.3)',
        borderwidth=1,
    ),
    xaxis=dict(gridcolor='rgba(148, 163, 184, 0.12)', zeroline=False),
    yaxis=dict(gridcolor='rgba(148, 163, 184, 0.12)', zeroline=False),
)


def _apply_layout(fig, **overrides):
    """Apply shared layout with optional overrides."""
    layout = {**_CHART_LAYOUT, **overrides}
    fig.update_layout(**layout)


def chart_return_distribution(data, ticker):
    """Return distribution histogram with normal overlay."""
    returns = data['Daily_Return'].dropna()
    returns_pct = (returns * 100).tolist()  # Convert to percentage list
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=returns_pct, name='Actual Returns', nbinsx=50,
        histnorm='probability density',
        marker_color='rgba(99, 102, 241, 0.7)',
        marker_line_color='rgba(99, 102, 241, 1)',
        marker_line_width=1, opacity=0.8,
    ))
    mu = float(np.mean(returns_pct))
    sigma = float(np.std(returns_pct))
    x_range = np.linspace(min(returns_pct), max(returns_pct), 100).tolist()
    normal_dist = [float(scipy_norm.pdf(x, mu, sigma)) for x in x_range]
    fig.add_trace(go.Scatter(
        x=x_range, y=normal_dist, name='Normal Distribution',
        line=dict(color='#f43f5e', width=3), mode='lines'
    ))
    _apply_layout(fig,
        title=f'{ticker} Daily Return Distribution',
        xaxis_title='Daily Returns (%)', yaxis_title='Probability Density',
        showlegend=True,
    )
    return json.loads(fig.to_json())


def chart_cumulative_returns(data, ticker):
    """Cumulative returns line chart."""
    cumulative = (1 + data['Daily_Return']).cumprod()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[d.isoformat() for d in cumulative.index],
        y=cumulative.values.tolist(),
        name='Cumulative Return', fill='tozeroy',
        line=dict(color='#10b981', width=2),
        fillcolor='rgba(16, 185, 129, 0.15)'
    ))
    _apply_layout(fig,
        title=f'{ticker} Cumulative Returns',
        xaxis_title='Date', yaxis_title='Growth (1 = initial)',
    )
    return json.loads(fig.to_json())


def chart_drawdown(data, ticker):
    """Drawdown chart."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[d.isoformat() for d in data.index],
        y=(data['Drawdown'] * 100).values.tolist(),
        name='Drawdown', fill='tozeroy',
        line=dict(color='#ef4444', width=2),
        fillcolor='rgba(239, 68, 68, 0.2)'
    ))
    _apply_layout(fig,
        title=f'{ticker} Drawdown',
        xaxis_title='Date', yaxis_title='Drawdown (%)',
    )
    return json.loads(fig.to_json())


def chart_rolling_volatility(data, ticker, windows=[30, 90]):
    """Rolling volatility chart."""
    fig = go.Figure()
    colors = ['#8b5cf6', '#f59e0b']
    for i, window in enumerate(windows):
        col = f'Rolling_Vol_{window}D'
        if col in data.columns:
            fig.add_trace(go.Scatter(
                x=[d.isoformat() for d in data.index],
                y=(data[col] * 100).values.tolist(),
                name=f'{window}-Day Volatility',
                line=dict(color=colors[i % len(colors)], width=2)
            ))
    avg_vol = data['Daily_Return'].std() * np.sqrt(252) * 100
    fig.add_hline(y=avg_vol, line_dash='dash', line_color='#94a3b8',
                  annotation_text=f'Average: {avg_vol:.1f}%')
    _apply_layout(fig,
        title=f'{ticker} Rolling Volatility (Annualized)',
        xaxis_title='Date', yaxis_title='Volatility (%)',
    )
    return json.loads(fig.to_json())


def chart_rolling_sharpe(data, ticker, windows=[30, 90]):
    """Rolling Sharpe ratio chart."""
    fig = go.Figure()
    colors = ['#06b6d4', '#a78bfa']
    for i, window in enumerate(windows):
        col = f'Rolling_Sharpe_{window}D'
        if col in data.columns:
            fig.add_trace(go.Scatter(
                x=[d.isoformat() for d in data.index],
                y=data[col].values.tolist(),
                name=f'{window}-Day Sharpe',
                line=dict(color=colors[i % len(colors)], width=2)
            ))
    fig.add_hline(y=0, line_dash='solid', line_color='#475569', line_width=1)
    fig.add_hline(y=1, line_dash='dash', line_color='#f59e0b', annotation_text='Good (>1)')
    fig.add_hline(y=2, line_dash='dash', line_color='#10b981', annotation_text='Excellent (>2)')
    _apply_layout(fig,
        title=f'{ticker} Rolling Sharpe Ratio',
        xaxis_title='Date', yaxis_title='Sharpe Ratio',
    )
    return json.loads(fig.to_json())


def chart_bollinger_bands(data, ticker):
    """Price with Bollinger Bands chart."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[d.isoformat() for d in data.index], y=data['Close'].values.tolist(),
        name='Price', line=dict(color='#e2e8f0', width=2)
    ))
    if 'BB_Upper' in data.columns:
        fig.add_trace(go.Scatter(
            x=[d.isoformat() for d in data.index], y=data['BB_Upper'].values.tolist(),
            name='Upper Band', line=dict(color='#ef4444', width=1, dash='dash')
        ))
        fig.add_trace(go.Scatter(
            x=[d.isoformat() for d in data.index], y=data['BB_Lower'].values.tolist(),
            name='Lower Band', line=dict(color='#10b981', width=1, dash='dash'),
            fill='tonexty', fillcolor='rgba(148, 163, 184, 0.1)'
        ))
    if 'SMA' in data.columns:
        fig.add_trace(go.Scatter(
            x=[d.isoformat() for d in data.index], y=data['SMA'].values.tolist(),
            name='20-Day SMA', line=dict(color='#6366f1', width=1.5)
        ))
    _apply_layout(fig,
        title=f'{ticker} Price with Bollinger Bands',
        xaxis_title='Date', yaxis_title='Price',
    )
    return json.loads(fig.to_json())


# ─── Master Analysis Function ───────────────────────────────────────────

def run_full_analysis(ticker, period='2y', risk_free_rate=0.04):
    """
    Run complete stock analysis and return all results as a JSON-serializable dict.
    """
    # Fetch data
    data, stock_info = fetch_stock_data(ticker, period)
    if data is None:
        return {'error': f'No data found for ticker "{ticker}". Please check the symbol and try again.'}

    # Calculate all metrics
    data = calculate_returns(data)
    desc_stats = calculate_descriptive_stats(data)
    data = calculate_rolling_statistics(data, windows=[30, 90])

    sharpe = calculate_sharpe_ratio(data, risk_free_rate)
    sortino = calculate_sortino_ratio(data, risk_free_rate)
    var_results = calculate_var(data, confidence_levels=[0.95, 0.99])
    cvar_results = calculate_cvar(data, confidence_levels=[0.95, 0.99])
    max_dd, dd_start, dd_end, dd_duration = calculate_max_drawdown(data)
    normality = test_normality(data)
    data = calculate_bollinger_bands(data)

    returns = data['Daily_Return'].dropna()
    annual_return = float(returns.mean() * 252)
    annual_vol = float(returns.std() * np.sqrt(252))

    # Generate all charts
    charts = {
        'return_distribution': chart_return_distribution(data, ticker),
        'cumulative_returns': chart_cumulative_returns(data, ticker),
        'drawdown': chart_drawdown(data, ticker),
        'rolling_volatility': chart_rolling_volatility(data, ticker),
        'rolling_sharpe': chart_rolling_sharpe(data, ticker),
        'bollinger_bands': chart_bollinger_bands(data, ticker),
    }

    # Rating helpers
    def sharpe_rating(s):
        if s < 0: return {'label': 'Poor', 'color': 'red'}
        if s < 1: return {'label': 'Suboptimal', 'color': 'orange'}
        if s < 2: return {'label': 'Good', 'color': 'green'}
        if s < 3: return {'label': 'Very Good', 'color': 'teal'}
        return {'label': 'Excellent', 'color': 'gold'}

    def sortino_rating(s):
        if s < 0: return {'label': 'Poor', 'color': 'red'}
        if s < 1: return {'label': 'Suboptimal', 'color': 'orange'}
        if s < 2: return {'label': 'Good', 'color': 'green'}
        if s < 3: return {'label': 'Very Good', 'color': 'teal'}
        return {'label': 'Excellent', 'color': 'gold'}

    # Summary metrics
    positive_days = int(len(returns[returns > 0]))
    negative_days = int(len(returns[returns < 0]))
    total_days = int(len(returns))

    result = {
        'ticker': ticker.upper(),
        'period': period,
        'stock_info': stock_info or {'name': ticker},
        'date_range': {
            'start': str(data.index[0].date()),
            'end': str(data.index[-1].date()),
        },
        'current_price': float(data['Close'].iloc[-1]),
        'summary': {
            'trading_days': total_days,
            'annual_return': annual_return,
            'annual_volatility': annual_vol,
            'positive_days': positive_days,
            'negative_days': negative_days,
            'pct_positive': float(positive_days / total_days * 100) if total_days > 0 else 0,
        },
        'descriptive_stats': desc_stats,
        'risk_metrics': {
            'sharpe': sharpe,
            'sharpe_rating': sharpe_rating(sharpe),
            'sortino': sortino,
            'sortino_rating': sortino_rating(sortino),
            'max_drawdown': max_dd,
            'dd_start': dd_start,
            'dd_end': dd_end,
            'dd_duration': dd_duration,
            'var': var_results,
            'cvar': cvar_results,
        },
        'normality': normality,
        'charts': charts,
    }

    return result
