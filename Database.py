import json, os
DB_FILE=os.path.join(os.path.dirname(__file__),"orders.json")
def _load():
    if not os.path.exists(DB_FILE): return []
    try: return json.load(open(DB_FILE))
    except: return []
def save_order(o):
    rows=_load(); rows.append(o); json.dump(rows,open(DB_FILE,"w"),indent=2); return o
def list_orders(): return _load()
