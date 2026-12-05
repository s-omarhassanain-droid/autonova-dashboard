"""Generates synthetic AutoNova Motors data -> autonova_data.xlsx (3 sheets) and demo.db (SQLite)."""
import random, sqlite3
import pandas as pd

random.seed(203)  # reproducible data

# (id, name, country, employees, capacity units/month, opened)
factories = [(1,'Toyota City Plant','Japan',5200,9000,1985),(2,'Kentucky Plant','USA',4800,8500,1988),
             (3,'Istanbul Plant','Turkey',2600,5000,1994),(4,'Pune Plant','India',3100,6000,2001),
             (5,'Rayong Plant','Thailand',2900,5500,1996),(6,'Cairo Plant','Egypt',1800,3500,2012)]
# (id, name, category, unit price $, unit cost $)
products = [(1,'Sedan','Passenger',24000,18500),(2,'SUV','Passenger',32000,24500),(3,'Hatchback','Passenger',19000,15000),
            (4,'Pickup','Commercial',35000,27500),(5,'EV','Electric',42000,35000)]
makes = {1:[1,2,5],2:[2,4,5],3:[1,3],4:[3,1,2],5:[4,2,3],6:[1,3,5]}   # which factory builds which product
defect_rate = {1:.010,2:.014,3:.022,4:.019,5:.016,6:.025}
growth = {1:.03,2:.06,3:.02,4:.04,5:.18}                                # yearly growth per product

rows, rid = [], 1
for f in factories:
    fid, cap = f[0], f[4]
    for y in (2023, 2024, 2025):
        for m in range(1, 13):
            season = 1 + 0.08 * (1 if m in (3, 6, 11, 12) else -0.5 if m in (1, 2, 8) else 0)
            for p in makes[fid]:
                units = int(cap * 0.8 / len(makes[fid]) * (1 + growth[p]) ** (y - 2023) * season * random.uniform(.9, 1.1))
                defects = int(units * defect_rate[fid] * random.uniform(.7, 1.3))
                rows.append((rid, fid, p, y, m, units, defects, round(random.uniform(8, 40), 1)))
                rid += 1

df_f = pd.DataFrame(factories, columns=['factory_id','name','country','employees','capacity_per_month','opened_year'])
df_p = pd.DataFrame(products, columns=['product_id','name','category','unit_price','unit_cost'])
df_r = pd.DataFrame(rows, columns=['record_id','factory_id','product_id','year','month','units_produced','defects','downtime_hours'])

with pd.ExcelWriter('autonova_data.xlsx') as xw:           # static Excel tables (for the report)
    df_f.to_excel(xw, sheet_name='factories', index=False); df_p.to_excel(xw, sheet_name='products', index=False); df_r.to_excel(xw, sheet_name='production', index=False)
con = sqlite3.connect('demo.db')                           # SQLite database used by Flask
for n, d in (('factories', df_f), ('products', df_p), ('production', df_r)):
    d.to_sql(n, con, if_exists='replace', index=False)
con.close()
print('built', len(df_r), 'production rows')
