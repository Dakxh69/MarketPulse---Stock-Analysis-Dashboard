# -*- coding: utf-8 -*-
"""
Flask web server for the Market Statistics Analyzer.
"""

from flask import Flask, render_template, request, jsonify
from analyzer import run_full_analysis

app = Flask(__name__)


@app.route('/')
def index():
    """Serve the main dashboard page."""
    return render_template('index.html')


@app.route('/api/analyze', methods=['POST'])
def analyze():
    """Run stock analysis and return results as JSON."""
    data = request.get_json()
    if not data or 'ticker' not in data:
        return jsonify({'error': 'Please provide a stock ticker symbol.'}), 400

    ticker = data['ticker'].strip().upper()
    period = data.get('period', '2y')

    if not ticker:
        return jsonify({'error': 'Ticker symbol cannot be empty.'}), 400

    valid_periods = ['1y', '2y', '5y', '10y']
    if period not in valid_periods:
        period = '2y'

    try:
        result = run_full_analysis(ticker, period=period)
        if 'error' in result:
            return jsonify(result), 404
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
