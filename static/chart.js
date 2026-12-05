// AutoNova dashboard: fetches JSON from Flask (/api/...) and draws amCharts 5 charts.
const roots = {};
function mk(id) {                                   // (re)create a chart root, disposing the old one
  if (roots[id]) roots[id].dispose();
  const r = am5.Root.new(id); r.setThemes([am5themes_Animated.new(r)]); roots[id] = r; return r;
}
const get = url => fetch(url).then(r => r.json());
function lbl(root, text, rot) { return am5.Label.new(root, {text, rotation: rot, x: am5.p50, y: rot ? am5.p50 : undefined, centerX: am5.p50}); }

function axes(root, chart, cat) {                   // shared category X + value Y axes
  const xr = am5xy.AxisRendererX.new(root, {minGridDistance: 25}); xr.labels.template.setAll({fontSize: 11});
  const x = chart.xAxes.push(am5xy.CategoryAxis.new(root, {categoryField: cat, renderer: xr}));
  const y = chart.yAxes.push(am5xy.ValueAxis.new(root, {renderer: am5xy.AxisRendererY.new(root, {})}));
  return {x, y};
}
function bar(id, data, cat, val, xt, yt) {          // column chart (factory units, defect rate)
  const root = mk(id), chart = root.container.children.push(am5xy.XYChart.new(root, {panX: false, panY: false}));
  chart.set("cursor", am5xy.XYCursor.new(root, {}));
  const {x, y} = axes(root, chart, cat);
  x.children.push(lbl(root, xt)); y.children.unshift(lbl(root, yt, -90));
  const s = chart.series.push(am5xy.ColumnSeries.new(root, {xAxis: x, yAxis: y, valueYField: val, categoryXField: cat,
    tooltip: am5.Tooltip.new(root, {labelText: "{categoryX}: {valueY}"})}));
  s.columns.template.setAll({cornerRadiusTL: 4, cornerRadiusTR: 4});
  s.columns.template.adapters.add("fill", (f, t) => chart.get("colors").getIndex(s.columns.indexOf(t)));
  x.data.setAll(data); s.data.setAll(data); s.appear(800);
}
function line(id, res) {                            // multi-series line chart with legend
  const root = mk(id), chart = root.container.children.push(am5xy.XYChart.new(root, {layout: root.verticalLayout}));
  chart.set("cursor", am5xy.XYCursor.new(root, {}));
  const {x, y} = axes(root, chart, "month");
  x.get("renderer").labels.template.setAll({rotation: -90, centerY: am5.p50, centerX: am5.p100});
  x.children.push(lbl(root, "Month")); y.children.unshift(lbl(root, "Units produced", -90));
  res.series.forEach(n => { const s = chart.series.push(am5xy.LineSeries.new(root, {name: n, xAxis: x, yAxis: y,
    valueYField: n, categoryXField: "month", tooltip: am5.Tooltip.new(root, {labelText: "{name}: {valueY}"})}));
    s.strokes.template.set("strokeWidth", 2); s.data.setAll(res.data); });
  x.data.setAll(res.data);
  const lg = chart.children.push(am5.Legend.new(root, {centerX: am5.p50, x: am5.p50})); lg.data.setAll(chart.series.values);
}
function donut(id, data) {                          // product mix
  const root = mk(id), chart = root.container.children.push(am5percent.PieChart.new(root, {layout: root.verticalLayout, innerRadius: am5.percent(50)}));
  const s = chart.series.push(am5percent.PieSeries.new(root, {valueField: "units", categoryField: "product"}));
  s.labels.template.set("visible", false); s.ticks.template.set("visible", false);
  s.data.setAll(data);
  const lg = chart.children.push(am5.Legend.new(root, {centerX: am5.p50, x: am5.p50})); lg.data.setAll(s.dataItems);
}

function state() {                                  // read the current filter values
  return {year: document.querySelector('input[name=year]:checked').value, factory: document.getElementById('factory').value,
          products: [...document.querySelectorAll('.prod:checked')].map(c => c.value).join(',')};
}
async function refresh() {
  const s = state(), qs = `year=${s.year}&factory=${s.factory}`;
  const k = await get('/api/kpis?' + qs);
  document.getElementById('k-units').textContent = k.units.toLocaleString();
  document.getElementById('k-revenue').textContent = k.revenue.toLocaleString();
  document.getElementById('k-profit').textContent = k.profit.toLocaleString();
  document.getElementById('k-defect').textContent = k.defect_rate;
  document.getElementById('k-down').textContent = k.downtime.toLocaleString();
  bar('factories', await get('/api/by-factory?' + qs), 'factory', 'units', 'Factory', 'Units produced');
  bar('defects', await get('/api/defects?' + qs), 'factory', 'rate', 'Factory', 'Defect rate (%)');
  donut('mix', await get('/api/mix?' + qs));
  line('trend', await get(`/api/trend?${qs}&products=${s.products}`));
}
document.addEventListener('DOMContentLoaded', async () => {
  const m = await get('/api/meta');
  document.getElementById('factory').innerHTML = '<option value="0">All factories</option>' + m.factories.map(f => `<option value="${f.id}">${f.name}</option>`).join('');
  document.getElementById('products').innerHTML = m.products.map(p => `<label><input type="checkbox" class="prod" value="${p.id}" checked> ${p.name}</label>`).join('');
  document.querySelectorAll('input, select').forEach(e => e.addEventListener('change', refresh));
  refresh();
});
