/**
 * MarketPulse — Client-side Dashboard Logic
 */

(function () {
    'use strict';

    const form = document.getElementById('search-form');
    const tickerInput = document.getElementById('ticker-input');
    const periodSelect = document.getElementById('period-select');
    const exchangeSelect = document.getElementById('exchange-select');
    const analyzeBtn = document.getElementById('analyze-btn');
    const loadingSection = document.getElementById('loading-section');
    const loadingTicker = document.getElementById('loading-ticker');
    const errorSection = document.getElementById('error-section');
    const errorMessage = document.getElementById('error-message');
    const errorDismiss = document.getElementById('error-dismiss');
    const resultsSection = document.getElementById('results-section');

    const loaderSteps = ['step-fetch', 'step-calc', 'step-risk', 'step-chart'];

    // ── Quick pick buttons ──────────────────────────────────
    document.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            tickerInput.value = btn.dataset.ticker;
            const exchange = btn.dataset.exchange || '';
            exchangeSelect.value = exchange;
            form.dispatchEvent(new Event('submit'));
        });
    });

    // ── Error dismiss ───────────────────────────────────────
    errorDismiss.addEventListener('click', () => {
        errorSection.classList.add('hidden');
        tickerInput.focus();
    });

    // ── Form submit ─────────────────────────────────────────
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const rawTicker = tickerInput.value.trim().toUpperCase();
        if (!rawTicker) return;

        const suffix = exchangeSelect.value;
        // Only append suffix if ticker doesn't already have one
        const ticker = (rawTicker.includes('.') || !suffix) ? rawTicker : rawTicker + suffix;

        showLoading(ticker);
        hideError();
        hideResults();

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ticker, period: periodSelect.value }),
            });

            const data = await response.json();
            hideLoading();

            if (data.error) {
                showError(data.error);
                return;
            }

            renderDashboard(data);
        } catch (err) {
            hideLoading();
            showError('Failed to connect to the analysis server. Please try again.');
        }
    });

    // ── Loading animation ───────────────────────────────────
    let loadingInterval;

    function showLoading(ticker) {
        loadingSection.classList.remove('hidden');
        loadingTicker.textContent = ticker;
        analyzeBtn.disabled = true;

        // Animate steps
        let step = 0;
        loaderSteps.forEach(id => {
            const el = document.getElementById(id);
            el.classList.remove('active', 'done');
        });
        document.getElementById(loaderSteps[0]).classList.add('active');

        loadingInterval = setInterval(() => {
            if (step > 0 && step <= loaderSteps.length) {
                document.getElementById(loaderSteps[step - 1]).classList.remove('active');
                document.getElementById(loaderSteps[step - 1]).classList.add('done');
            }
            if (step < loaderSteps.length) {
                document.getElementById(loaderSteps[step]).classList.add('active');
            }
            step++;
            if (step > loaderSteps.length) step = loaderSteps.length;
        }, 1500);
    }

    function hideLoading() {
        loadingSection.classList.add('hidden');
        analyzeBtn.disabled = false;
        clearInterval(loadingInterval);
    }

    function showError(msg) { errorMessage.textContent = msg; errorSection.classList.remove('hidden'); }
    function hideError() { errorSection.classList.add('hidden'); }
    function hideResults() { resultsSection.classList.add('hidden'); }

    // ── Render Dashboard ────────────────────────────────────
    function renderDashboard(data) {
        resultsSection.classList.remove('hidden');

        // Stock header
        const info = data.stock_info || {};
        document.getElementById('stock-name').textContent = info.name || data.ticker;
        document.getElementById('stock-ticker-badge').textContent = data.ticker;
        document.getElementById('stock-sector').textContent = info.sector && info.sector !== 'N/A' ? info.sector : '';
        if (!info.sector || info.sector === 'N/A') document.getElementById('stock-sector').style.display = 'none';
        else document.getElementById('stock-sector').style.display = '';

        // Currency symbol based on exchange
        const currency = (info.currency || 'USD').toUpperCase();
        const currencySymbol = currency === 'INR' ? '₹' : currency === 'GBP' ? '£' : currency === 'EUR' ? '€' : '$';
        document.getElementById('stock-price').textContent = `${currencySymbol}${data.current_price.toFixed(2)}`;
        document.getElementById('date-range-text').textContent = `${data.date_range.start} → ${data.date_range.end}`;

        // Metrics cards
        const s = data.summary;
        const r = data.risk_metrics;
        setText('val-annual-return', formatPct(s.annual_return));
        setText('val-annual-vol', formatPct(s.annual_volatility));
        setText('val-sharpe', r.sharpe.toFixed(4));
        setText('val-sortino', r.sortino.toFixed(4));
        setText('val-max-dd', formatPct(r.max_drawdown));
        setText('val-var95', formatPct(r.var.VaR_95.Historical));

        setBadge('badge-sharpe', r.sharpe_rating);
        setBadge('badge-sortino', r.sortino_rating);

        // Color annual return
        const arEl = document.getElementById('val-annual-return');
        arEl.style.color = s.annual_return >= 0 ? 'var(--accent-green)' : 'var(--accent-red)';

        // Stats bar
        setText('val-trading-days', s.trading_days);
        setText('val-positive-days', s.positive_days);
        setText('val-negative-days', s.negative_days);
        setText('val-pct-positive', s.pct_positive.toFixed(1) + '%');
        setText('val-best-day', formatPct(data.descriptive_stats.Max));
        setText('val-worst-day', formatPct(data.descriptive_stats.Min));

        // Charts
        renderChart('chart-bollinger', data.charts.bollinger_bands);
        renderChart('chart-cumulative', data.charts.cumulative_returns);
        renderChart('chart-distribution', data.charts.return_distribution);
        renderChart('chart-drawdown', data.charts.drawdown);
        renderChart('chart-rolling-vol', data.charts.rolling_volatility);
        renderChart('chart-rolling-sharpe', data.charts.rolling_sharpe);

        // VaR table
        populateVarTable(r.var, r.cvar);

        // Descriptive stats table
        populateDescTable(data.descriptive_stats);

        // Normality table
        populateNormalityTable(data.normality);

        // Drawdown details
        populateDDDetails(r);

        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // ── Chart Rendering ─────────────────────────────────────
    function renderChart(containerId, chartData) {
        if (!chartData) return;
        const container = document.getElementById(containerId);
        const plotlyConfig = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['select2d', 'lasso2d', 'sendDataToCloud'],
            displaylogo: false,
        };
        Plotly.react(container, chartData.data, chartData.layout, plotlyConfig);
    }

    // ── Populate Tables ─────────────────────────────────────
    function populateVarTable(varData, cvarData) {
        const tbody = document.querySelector('#var-table tbody');
        tbody.innerHTML = '';
        ['95', '99'].forEach(level => {
            const key = `VaR_${level}`;
            const v = varData[key];
            if (!v) return;
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${level}%</td>
                <td>${formatPct(v.Historical)}</td>
                <td>${formatPct(v.Parametric)}</td>
                <td>${formatPct(v['Cornish-Fisher'])}</td>
            `;
            tbody.appendChild(row);
        });
        // CVaR row
        ['95', '99'].forEach(level => {
            const key = `CVaR_${level}`;
            const cv = cvarData ? cvarData[key] : null;
            if (cv == null) return;
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>CVaR ${level}%</td>
                <td>${formatPct(cv)}</td>
                <td>—</td>
                <td>—</td>
            `;
            tbody.appendChild(row);
        });
    }

    function populateDescTable(stats) {
        const tbody = document.querySelector('#desc-table tbody');
        tbody.innerHTML = '';
        const keys = ['Mean', 'Median', 'Std Dev', 'Skewness', 'Kurtosis', 'Variance', '25th Percentile', '75th Percentile'];
        keys.forEach(k => {
            if (stats[k] == null) return;
            const row = document.createElement('tr');
            const val = typeof stats[k] === 'number' ? stats[k].toFixed(6) : stats[k];
            row.innerHTML = `<td>${k}</td><td>${val}</td>`;
            tbody.appendChild(row);
        });
    }

    function populateNormalityTable(normality) {
        const tbody = document.querySelector('#normality-table tbody');
        tbody.innerHTML = '';
        if (normality.jarque_bera) {
            const jb = normality.jarque_bera;
            tbody.innerHTML += `<tr>
                <td>Jarque-Bera</td>
                <td>${jb.statistic.toFixed(4)}</td>
                <td>${jb.p_value.toFixed(6)}</td>
                <td>${jb.normal ? '<span style="color:var(--accent-green)">✓ Yes</span>' : '<span style="color:var(--accent-red)">✗ No</span>'}</td>
            </tr>`;
        }
        if (normality.shapiro_wilk) {
            const sw = normality.shapiro_wilk;
            tbody.innerHTML += `<tr>
                <td>Shapiro-Wilk</td>
                <td>${sw.statistic.toFixed(4)}</td>
                <td>${sw.p_value.toFixed(6)}</td>
                <td>${sw.normal ? '<span style="color:var(--accent-green)">✓ Yes</span>' : '<span style="color:var(--accent-red)">✗ No</span>'}</td>
            </tr>`;
        }
    }

    function populateDDDetails(risk) {
        const container = document.getElementById('dd-details');
        container.innerHTML = `
            <div class="dd-item"><span class="dd-item-label">Maximum Drawdown</span><span class="dd-item-value" style="color:var(--accent-red)">${formatPct(risk.max_drawdown)}</span></div>
            <div class="dd-item"><span class="dd-item-label">Peak Date</span><span class="dd-item-value">${risk.dd_start}</span></div>
            <div class="dd-item"><span class="dd-item-label">Bottom Date</span><span class="dd-item-value">${risk.dd_end}</span></div>
            <div class="dd-item"><span class="dd-item-label">Duration</span><span class="dd-item-value">${risk.dd_duration} days</span></div>
            <div class="dd-item"><span class="dd-item-label">VaR 99% (Historical)</span><span class="dd-item-value">${formatPct(risk.var.VaR_99.Historical)}</span></div>
            <div class="dd-item"><span class="dd-item-label">CVaR 99%</span><span class="dd-item-value">${formatPct(risk.cvar.CVaR_99)}</span></div>
        `;
    }

    // ── Helpers ──────────────────────────────────────────────
    function setText(id, val) { document.getElementById(id).textContent = val; }

    function formatPct(val) {
        if (val == null || isNaN(val)) return '—';
        return (val * 100).toFixed(2) + '%';
    }

    function setBadge(id, rating) {
        const el = document.getElementById(id);
        if (!rating) { el.textContent = ''; el.className = 'metric-badge'; return; }
        el.textContent = rating.label;
        el.className = 'metric-badge badge-' + rating.color;
    }
})();
