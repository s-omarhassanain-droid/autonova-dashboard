"""Flask server for the AutoNova Motors dashboard: reads demo.db and serves JSON to amCharts."""
import os
import pandas as pd
from flask import Flask, jsonify, render_template, request
from sqlalchemy import create_engine, text

if not os.path.exists('demo.db'):          # build the database on first run
    import build_data
engine = create_engine('sqlite:///demo.db')
app = Flask(__name__)

def q(sql, **params):
    """Run a SQL query and return a DataFrame."""
    return pd.read_sql(text(sql), engine, params=params)

YEAR = "(:y=0 OR r.year=:y)"               # year=0 means all years
FACT = "(:f=0 OR r.factory_id=:f)"          # factory=0 means all factories

def args():
    return int(request.args.get('year', 0)), int(request.args.get('factory', 0))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/meta')                     # fills the filter controls
def meta():
    return jsonify(factories=q("SELECT factory_id id, name FROM factories").to_dict('records'),
                   products=q("SELECT product_id id, name FROM products").to_dict('records'))

@app.route('/api/kpis')                     # KPI cards
def kpis():
    y, f = args()
    d = q(f"""SELECT SUM(units_produced) units, SUM(defects) defects, SUM(downtime_hours) downtime,
              SUM(units_produced*p.unit_price) revenue, SUM(units_produced*(p.unit_price-p.unit_cost)) profit
              FROM production r JOIN products p USING(product_id) WHERE {YEAR} AND {FACT}""", y=y, f=f).iloc[0]
    return jsonify(units=int(d.units), revenue=round(d.revenue/1e6, 1), profit=round(d.profit/1e6, 1),
                   defect_rate=round(100*d.defects/d.units, 2), downtime=round(d.downtime))

@app.route('/api/by-factory')               # bar chart
def by_factory():
    y, _ = args()
    return jsonify(q(f"""SELECT f.name factory, SUM(units_produced) units FROM production r
                         JOIN factories f USING(factory_id) WHERE {YEAR} GROUP BY f.name ORDER BY units DESC""", y=y).to_dict('records'))

@app.route('/api/defects')                  # defect-rate column chart
def defects():
    y, _ = args()
    return jsonify(q(f"""SELECT f.name factory, ROUND(100.0*SUM(defects)/SUM(units_produced),2) rate FROM production r
                         JOIN factories f USING(factory_id) WHERE {YEAR} GROUP BY f.name ORDER BY rate DESC""", y=y).to_dict('records'))

@app.route('/api/mix')                      # donut chart
def mix():
    y, f = args()
    return jsonify(q(f"""SELECT p.name product, SUM(units_produced) units FROM production r
                         JOIN products p USING(product_id) WHERE {YEAR} AND {FACT} GROUP BY p.name""", y=y, f=f).to_dict('records'))

@app.route('/api/trend')                    # line chart, one series per ticked product
def trend():
    _, f = args()
    ids = [int(i) for i in request.args.get('products', '').split(',') if i]
    d = q(f"""SELECT r.year||'-'||substr('0'||r.month,-2) month, p.name product, p.product_id pid, SUM(units_produced) units
              FROM production r JOIN products p USING(product_id) WHERE {FACT} GROUP BY month, p.name, p.product_id ORDER BY month""", f=f)
    d = d[d.pid.isin(ids)]
    wide = d.pivot(index='month', columns='product', values='units').fillna(0).astype(int).reset_index()
    return jsonify(series=[c for c in wide.columns if c != 'month'], data=wide.to_dict('records'))

if __name__ == '__main__':
    app.run(debug=True)
