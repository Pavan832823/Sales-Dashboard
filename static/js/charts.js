/**
 * charts.js  –  SalesPulse Dashboard
 * All Plotly chart rendering + KPI population
 */

/* ── Global state ─────────────────────────────────────────────────────────── */
const STATE = { monthlyMode: 'revenue' };

/* ── Plotly theme ─────────────────────────────────────────────────────────── */
const THEME = {
  bg:         'rgba(0,0,0,0)',
  paper_bg:   'rgba(0,0,0,0)',
  font_color: '#8b92a5',
  grid_color: '#272c3a',
  amber:      '#f5a623',
  teal:       '#2dd4bf',
  violet:     '#8b5cf6',
  rose:       '#f43f5e',
  green:      '#22c55e',
  blue:       '#38bdf8',
  palette:    ['#f5a623','#2dd4bf','#8b5cf6','#f43f5e','#22c55e','#38bdf8','#fb923c','#e879f9'],
};

const BASE_LAYOUT = {
  paper_bgcolor: THEME.paper_bg,
  plot_bgcolor:  THEME.bg,
  font: { family: "'DM Sans', sans-serif", color: THEME.font_color, size: 12 },
  margin: { t: 10, b: 40, l: 65, r: 20 },
  colorway: THEME.palette,
  xaxis: { gridcolor: THEME.grid_color, linecolor: THEME.grid_color, zeroline: false },
  yaxis: { gridcolor: THEME.grid_color, linecolor: THEME.grid_color, zeroline: false },
  legend: { bgcolor: 'rgba(0,0,0,0)', font: { size: 11 } },
  hoverlabel: {
    bgcolor: '#1f2330', bordercolor: '#353d52',
    font: { family: "'DM Sans', sans-serif", size: 12, color: '#eef0f4' },
  },
};

const CONFIG = { displayModeBar: false, responsive: true };

/* ── Helpers ──────────────────────────────────────────────────────────────── */
const fmt   = n => '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
const fmtK  = n => n >= 1e6 ? '$' + (n/1e6).toFixed(2)+'M' : n >= 1e3 ? '$' + (n/1e3).toFixed(1)+'K' : '$'+n;
const pct   = n => Number(n).toFixed(1) + '%';

function getFilters() {
  return {
    year:        document.getElementById('f-year')?.value    || '',
    region:      document.getElementById('f-region')?.value  || '',
    category:    document.getElementById('f-category')?.value|| '',
    salesperson: document.getElementById('f-person')?.value  || '',
  };
}

function buildQuery(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v); });
  return params.toString() ? '?' + params.toString() : '';
}

async function apiFetch(path) {
  const qs = buildQuery(getFilters());
  const r  = await fetch(path + qs);
  return r.json();
}

/* ── KPI Cards ────────────────────────────────────────────────────────────── */
async function loadKPIs() {
  const d = await apiFetch('/api/kpis');

  document.getElementById('kpi-revenue').textContent    = fmtK(d.total_revenue);
  document.getElementById('kpi-revenue-sub').textContent= `${d.total_orders.toLocaleString()} total orders`;
  document.getElementById('kpi-deals').textContent      = d.won_deals.toLocaleString();
  document.getElementById('kpi-deals-sub').textContent  = `of ${d.total_orders.toLocaleString()} total`;
  document.getElementById('kpi-avg').textContent        = fmtK(d.avg_deal_value);
  document.getElementById('kpi-rate').textContent       = pct(d.conversion_rate);
  document.getElementById('kpi-rate-sub').textContent   = `${d.won_deals} won / ${d.total_orders} total`;
  document.getElementById('kpi-target').textContent     = pct(d.target_achievement);
  document.getElementById('kpi-target-sub').textContent = `Target: ${fmtK(d.total_target)}`;

  drawWinRateRing(d.conversion_rate);
  updateFilterSummary();
}

function drawWinRateRing(rate) {
  const canvas = document.getElementById('win-rate-ring');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const cx = 24, cy = 24, r = 18, lw = 5;
  ctx.clearRect(0, 0, 48, 48);
  // Track
  ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2);
  ctx.strokeStyle = '#272c3a'; ctx.lineWidth = lw; ctx.stroke();
  // Fill
  const angle = (rate / 100) * Math.PI * 2 - Math.PI/2;
  ctx.beginPath(); ctx.arc(cx, cy, r, -Math.PI/2, angle);
  ctx.strokeStyle = '#22c55e'; ctx.lineWidth = lw;
  ctx.lineCap = 'round'; ctx.stroke();
}

function updateFilterSummary() {
  const f = getFilters();
  const parts = [];
  if (f.year)        parts.push(f.year);
  if (f.region)      parts.push(f.region);
  if (f.category)    parts.push(f.category);
  if (f.salesperson) parts.push(f.salesperson);
  const el = document.getElementById('filter-summary');
  if (el) el.textContent = parts.length
    ? 'Filtered: ' + parts.join(' · ')
    : 'Showing all data · 2022 – 2024';
}

/* ── Monthly Trend ────────────────────────────────────────────────────────── */
async function loadMonthlyTrend() {
  const data = await apiFetch('/api/monthly_trend');
  const mode = STATE.monthlyMode;

  const x = data.map(d => d.month);
  const y = data.map(d => mode === 'revenue' ? d.revenue : d.orders);
  const yLabel = mode === 'revenue' ? 'Revenue ($)' : 'Orders';

  const trace = {
    x, y,
    type: 'scatter', mode: 'lines+markers',
    line:   { color: THEME.amber, width: 2.5, shape: 'spline' },
    marker: { color: THEME.amber, size: 5 },
    fill:   'tonexty',
    fillcolor: 'rgba(245,166,35,0.06)',
    name: yLabel,
    hovertemplate: mode === 'revenue'
      ? '<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>'
      : '<b>%{x}</b><br>Orders: %{y}<extra></extra>',
  };

  // Add moving average
  const window = 3;
  const ma = y.map((_, i) =>
    i < window - 1 ? null : y.slice(i - window + 1, i + 1).reduce((a,b)=>a+b)/window
  );
  const traceMA = {
    x, y: ma, type: 'scatter', mode: 'lines',
    line: { color: THEME.teal, width: 1.5, dash: 'dot' },
    name: '3-mo MA', hovertemplate: '<b>%{x}</b><br>MA: $%{y:,.0f}<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    xaxis: { ...BASE_LAYOUT.xaxis, tickangle: -45 },
    yaxis: { ...BASE_LAYOUT.yaxis, tickformat: mode === 'revenue' ? '$,.0f' : ',.0f' },
    margin: { ...BASE_LAYOUT.margin, b: 70 },
    height: 300,
    showlegend: true,
  };

  Plotly.react('chart-monthly', [trace, traceMA], layout, CONFIG);
}

/* ── Revenue by Region ────────────────────────────────────────────────────── */
async function loadRegionChart() {
  const data = await apiFetch('/api/revenue_by_region');

  const trace = {
    x: data.map(d => d.region),
    y: data.map(d => d.revenue),
    type: 'bar',
    marker: {
      color: data.map((_, i) => THEME.palette[i % THEME.palette.length]),
      opacity: 0.85,
      line: { color: 'rgba(0,0,0,0)', width: 0 },
    },
    hovertemplate: '<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>',
    name: 'Revenue',
  };

  const layout = {
    ...BASE_LAYOUT,
    yaxis: { ...BASE_LAYOUT.yaxis, tickformat: '$,.0f' },
    height: 280,
    bargap: 0.35,
  };

  Plotly.react('chart-region', [trace], layout, CONFIG);
}

/* ── Category Pie ─────────────────────────────────────────────────────────── */
async function loadCategoryChart() {
  const data = await apiFetch('/api/revenue_by_category');

  const trace = {
    labels:  data.map(d => d.category),
    values:  data.map(d => d.revenue),
    type:    'pie',
    hole:    0.55,
    marker:  { colors: THEME.palette },
    textinfo: 'percent',
    hovertemplate: '<b>%{label}</b><br>$%{value:,.0f}<br>%{percent}<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    height: 280,
    margin: { t: 10, b: 10, l: 10, r: 10 },
    legend: { ...BASE_LAYOUT.legend, orientation: 'v', x: 1.02, y: 0.5 },
    annotations: [{
      text: 'Revenue<br>Mix',
      x: 0.5, y: 0.5, font: { size: 13, color: '#eef0f4', family: "'Syne', sans-serif" },
      showarrow: false,
    }],
  };

  Plotly.react('chart-category', [trace], layout, CONFIG);
}

/* ── Top Products ─────────────────────────────────────────────────────────── */
async function loadProductsChart() {
  const data = await apiFetch('/api/top_products');
  const sorted = [...data].sort((a, b) => a.revenue - b.revenue);

  const trace = {
    x: sorted.map(d => d.revenue),
    y: sorted.map(d => d.product_name),
    type: 'bar', orientation: 'h',
    marker: {
      color: sorted.map(d => {
        const cats = ['Electronics','Software','Networking','Services','Office Supplies'];
        return THEME.palette[cats.indexOf(d.category) % THEME.palette.length];
      }),
      opacity: 0.85,
    },
    hovertemplate: '<b>%{y}</b><br>$%{x:,.0f}<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    xaxis: { ...BASE_LAYOUT.xaxis, tickformat: '$,.0f' },
    yaxis: { ...BASE_LAYOUT.yaxis, tickfont: { size: 11 } },
    height: 320,
    margin: { t: 10, b: 40, l: 200, r: 20 },
  };

  Plotly.react('chart-products', [trace], layout, CONFIG);
}

/* ── Sales Leaderboard ────────────────────────────────────────────────────── */
async function loadLeaderboard() {
  const data = await apiFetch('/api/salesperson_performance');
  const top  = data.slice(0, 8);
  const maxRev = top[0]?.revenue || 1;
  const medals = ['gold','silver','bronze'];

  const html = top.map((p, i) => `
    <div class="lb-row">
      <div class="lb-rank ${medals[i] || ''}">${i < 3 ? ['🥇','🥈','🥉'][i] : i+1}</div>
      <div class="lb-body" style="flex:1">
        <div class="lb-name">${p.salesperson}</div>
        <div class="lb-region">${p.region}</div>
      </div>
      <div class="lb-revenue">${fmtK(p.revenue)}</div>
      <div class="lb-bar-wrap">
        <div class="lb-bar" style="width:${(p.revenue/maxRev*100).toFixed(1)}%"></div>
      </div>
      <div class="lb-winrate">${p.win_rate}%</div>
    </div>
  `).join('');

  document.getElementById('leaderboard').innerHTML = html;
  loadTeamChart(data);
}

/* ── Team Performance Chart ──────────────────────────────────────────────── */
function loadTeamChart(data) {
  const top = data.slice(0, 8);

  const traceRev = {
    x:    top.map(d => d.salesperson.split(' ')[0]),
    y:    top.map(d => d.revenue),
    name: 'Revenue', type: 'bar',
    marker: { color: THEME.amber, opacity: .85 },
    hovertemplate: '<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>',
  };
  const traceTarget = {
    x:    top.map(d => d.salesperson.split(' ')[0]),
    y:    top.map(d => d.target),
    name: 'Target', type: 'bar',
    marker: { color: THEME.violet, opacity: .55 },
    hovertemplate: '<b>%{x}</b><br>Target: $%{y:,.0f}<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    barmode: 'group', bargap: 0.25, bargroupgap: 0.08,
    yaxis: { ...BASE_LAYOUT.yaxis, tickformat: '$,.0f' },
    height: 280,
  };

  Plotly.react('chart-team', [traceRev, traceTarget], layout, CONFIG);
}

/* ── Forecast Chart ───────────────────────────────────────────────────────── */
async function loadForecastChart() {
  const d = await fetch('/api/forecast').then(r => r.json());

  // Historical
  const histX = d.history.slice(-18).map(h => h.label);
  const histY = d.history.slice(-18).map(h => h.revenue);

  const traceHist = {
    x: histX, y: histY,
    type: 'scatter', mode: 'lines+markers',
    name: 'Historical',
    line:   { color: THEME.teal, width: 2 },
    marker: { color: THEME.teal, size: 4 },
    hovertemplate: '<b>%{x}</b><br>$%{y:,.0f}<extra></extra>',
  };

  // Forecast
  const foreX = d.forecast.map(f => f.label);
  const foreY = d.forecast.map(f => f.forecast);

  const traceFore = {
    x: foreX, y: foreY,
    type: 'scatter', mode: 'lines+markers',
    name: 'Forecast',
    line:   { color: THEME.violet, width: 2.5, dash: 'dot' },
    marker: { color: THEME.violet, size: 6, symbol: 'diamond' },
    fill:   'tonexty',
    fillcolor: 'rgba(139,92,246,0.05)',
    hovertemplate: '<b>%{x}</b><br>Forecast: $%{y:,.0f}<extra></extra>',
  };

  // Vertical divider
  const divider = {
    x: [histX[histX.length-1], histX[histX.length-1]],
    y: [Math.min(...histY, ...foreY) * 0.9, Math.max(...histY, ...foreY) * 1.1],
    type: 'scatter', mode: 'lines',
    line: { color: '#353d52', width: 1.5, dash: 'dot' },
    name: 'Now', showlegend: false,
  };

  const layout = {
    ...BASE_LAYOUT,
    yaxis: { ...BASE_LAYOUT.yaxis, tickformat: '$,.0f' },
    xaxis: { ...BASE_LAYOUT.xaxis, tickangle: -45 },
    height: 300,
    margin: { ...BASE_LAYOUT.margin, b: 70 },
    showlegend: true,
  };

  Plotly.react('chart-forecast', [traceHist, traceFore, divider], layout, CONFIG);
}

/* ── Deal Funnel ─────────────────────────────────────────────────────────── */
async function loadFunnelChart() {
  const d = await apiFetch('/api/deal_funnel');

  const trace = {
    type:  'funnel',
    x:     d.stages.map(s => s.count),
    y:     d.stages.map(s => s.stage),
    textinfo: 'value+percent initial',
    marker: { color: THEME.palette.slice(0, d.stages.length) },
    hovertemplate: '<b>%{y}</b><br>Count: %{x}<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    funnelmode: 'stack',
    height: 280,
    margin: { t: 10, b: 20, l: 130, r: 20 },
  };

  Plotly.react('chart-funnel', [trace], layout, CONFIG);
}

/* ── Growth Rate Chart ───────────────────────────────────────────────────── */
async function loadGrowthChart() {
  const data = await apiFetch('/api/growth_analysis');

  const positive = data.map(d => d.growth_rate >= 0 ? d.growth_rate : null);
  const negative = data.map(d => d.growth_rate < 0  ? d.growth_rate : null);

  const tracePos = {
    x: data.map(d => d.month), y: positive,
    type: 'bar', name: 'Growth',
    marker: { color: THEME.green, opacity: .8 },
    hovertemplate: '<b>%{x}</b><br>Growth: %{y:.1f}%<extra></extra>',
  };
  const traceNeg = {
    x: data.map(d => d.month), y: negative,
    type: 'bar', name: 'Decline',
    marker: { color: THEME.rose, opacity: .8 },
    hovertemplate: '<b>%{x}</b><br>Decline: %{y:.1f}%<extra></extra>',
  };

  const layout = {
    ...BASE_LAYOUT,
    barmode: 'overlay',
    yaxis: { ...BASE_LAYOUT.yaxis, tickformat: '.1f', ticksuffix: '%' },
    xaxis: { ...BASE_LAYOUT.xaxis, tickangle: -45 },
    height: 280,
    margin: { ...BASE_LAYOUT.margin, b: 70 },
  };

  Plotly.react('chart-growth', [tracePos, traceNeg], layout, CONFIG);
}

/* ── Filter options ─────────────────────────────────────────────────────── */
async function loadFilterOptions() {
  const d = await fetch('/api/filter_options').then(r => r.json());

  const populate = (id, items) => {
    const el = document.getElementById(id);
    if (!el) return;
    const first = el.options[0];
    el.innerHTML = '';
    el.add(first);
    items.forEach(v => { const o = new Option(v, v); el.add(o); });
  };

  populate('f-year',     d.years);
  populate('f-region',   d.regions);
  populate('f-category', d.categories);
  populate('f-person',   d.salespersons);
}

/* ── Init & refresh ─────────────────────────────────────────────────────── */
function loadAll() {
  loadKPIs();
  loadMonthlyTrend();
  loadRegionChart();
  loadCategoryChart();
  loadProductsChart();
  loadLeaderboard();
  loadForecastChart();
  loadFunnelChart();
  loadGrowthChart();
}

function exportData() {
  const qs = buildQuery(getFilters());
  window.open('/api/sales' + qs, '_blank');
}

/* ── Event wiring ───────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
  await loadFilterOptions();
  loadAll();

  document.getElementById('apply-filters')?.addEventListener('click', loadAll);
  document.getElementById('reset-filters')?.addEventListener('click', () => {
    ['f-year','f-region','f-category','f-person'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.selectedIndex = 0;
    });
    loadAll();
  });

  // Monthly trend toggle
  document.querySelectorAll('.toggle-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      STATE.monthlyMode = btn.dataset.mode;
      loadMonthlyTrend();
    });
  });

  // Sidebar active section on scroll
  const sections = ['overview','sales','regional','products','team','forecast'];
  const observer = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
        const link = document.querySelector(`.nav-item[data-section="${e.target.id}"]`);
        if (link) link.classList.add('active');
      }
    });
  }, { threshold: 0.3 });

  sections.forEach(id => {
    const el = document.getElementById(id);
    if (el) observer.observe(el);
  });

  // Sidebar scroll nav
  document.querySelectorAll('.nav-item').forEach(link => {
    link.addEventListener('click', e => {
      const section = link.dataset.section;
      const el = document.getElementById(section);
      if (el) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth' }); }
    });
  });
});