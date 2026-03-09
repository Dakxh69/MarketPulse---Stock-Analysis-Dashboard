# 📈 MarketPulse — Stock Analysis Dashboard

A quantitative stock analysis web app built with Flask and Plotly. Search **any stock ticker** (US, Indian NSE/BSE, London LSE) and get comprehensive statistical analysis with interactive charts.

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.0+-000000?logo=flask)
![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Charts-3F4F75?logo=plotly)

---

## ✨ Features

- **Search any stock** — US (AAPL, TSLA), India NSE/BSE (RELIANCE, TCS, INFY), London (VOD.L)
- **6 key metric cards** — Annual Return, Volatility, Sharpe Ratio, Sortino Ratio, Max Drawdown, VaR
- **6 interactive Plotly charts** — Bollinger Bands, Cumulative Returns, Return Distribution, Drawdown, Rolling Volatility, Rolling Sharpe
- **Detailed analytics tables** — VaR/CVaR breakdown, descriptive statistics, normality tests, drawdown details
- **Multi-exchange support** — Built-in exchange selector (US, NSE 🇮🇳, BSE 🇮🇳, LSE 🇬🇧)
- **Quick-pick buttons** — One-click analysis for popular US & Indian stocks
- **Currency-aware** — Shows ₹ for INR, $ for USD, £ for GBP
- **Premium dark-mode UI** — Glassmorphism design, animated backgrounds, micro-animations

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/<your-username>/market-analyzer.git
cd market-analyzer
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
python app.py
```

### 4. Open in browser
```
http://localhost:5000
```

---

## 📁 Project Structure

```
market-analyzer/
├── app.py                          # Flask server with API endpoints
├── analyzer.py                     # Refactored analysis module (returns structured data)
├── market_statistics_analyzer.py   # Original standalone analysis script
├── requirements.txt                # Python dependencies
├── .gitignore
├── README.md
├── templates/
│   └── index.html                  # Dashboard HTML (search, metrics, charts, tables)
└── static/
    ├── css/
    │   └── style.css               # Dark-mode glassmorphism styles
    └── js/
        └── app.js                  # Client-side logic (API calls, Plotly rendering)
```

---

## 🔧 Tech Stack

| Layer     | Technology |
|-----------|------------|
| Backend   | Python, Flask |
| Analysis  | pandas, NumPy, SciPy |
| Charts    | Plotly.js (client-side rendering from JSON) |
| Data      | Yahoo Finance (via `yfinance`) |
| Frontend  | Vanilla HTML/CSS/JS |
| Design    | Dark mode, glassmorphism, Inter font |

---

## 📊 Analysis Metrics

| Category | Metrics |
|----------|---------|
| **Returns** | Annual Return, Cumulative Returns, Daily Return Distribution |
| **Risk** | Sharpe Ratio, Sortino Ratio, Max Drawdown, VaR (95%/99%), CVaR |
| **Volatility** | Annual Volatility, Rolling 30/90-Day Volatility, Bollinger Bands |
| **Statistics** | Mean, Median, Std Dev, Skewness, Kurtosis, Variance |
| **Normality** | Jarque-Bera Test, Shapiro-Wilk Test |

---

## 📜 Files Description

- **`app.py`** — Flask web server. Serves the dashboard at `/` and exposes `/api/analyze` POST endpoint.
- **`analyzer.py`** — Refactored analysis module. All functions return structured data (dicts/lists) and Plotly charts as JSON. Contains `run_full_analysis()` master function.
- **`market_statistics_analyzer.py`** — Original standalone Python script for stock analysis with print-based output and inline Plotly visualization.

---

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

---

## 🙏 Acknowledgments

- [Yahoo Finance](https://finance.yahoo.com/) for market data via `yfinance`
- [Plotly](https://plotly.com/) for interactive charting
- [Google Fonts (Inter)](https://fonts.google.com/specimen/Inter) for typography
