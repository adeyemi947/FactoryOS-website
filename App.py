from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os, uuid, datetime
from paystack import create_subaccount, initiate_split_payment, get_reserve_status
from database import save_order, list_orders

app = Flask(__name__); CORS(app)
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
HQ_BANK = "PROVIDUS 9608194562"  # HQ gets ONLY 30%

@app.route("/")
def home(): return send_from_directory(FRONTEND_DIR, "index.html")
@app.route("/<path:path>")
def static_files(path): return send_from_directory(FRONTEND_DIR, path)

@app.route("/api/products")
def products(): return jsonify([{"id":1,"name":"Dog Training Blueprint","price":1000},{"id":2,"name":"Finance Blueprint","price":1000},{"id":3,"name":"Fitness Course","price":100}])

@app.route("/api/split/calculate", methods=["POST"])
def split_calc():
    d=request.json or {}; price=float(d.get("price",1000)); has_aff=d.get("has_affiliate",False)
    hq=round(price*0.30,2); seller=round(price-hq,2)
    if not has_aff: return jsonify({"price":price,"hq":hq,"hq_to":HQ_BANK,"seller":seller,"seller_to":"Seller Personal Account (Subaccount)","reserve":"10% held by Paystack 7 days, NOT by FactoryOS"})
    return jsonify({"price":price,"hq":hq,"hq_to":HQ_BANK,"seller":250,"affiliate":{"L1":300,"L2":100,"L3":50},"reserve":"10% held by Paystack 7 days, NOT by FactoryOS"})

@app.route("/api/paystack/initiate", methods=["POST"])
def initiate():
    d=request.json or {}; oid=str(uuid.uuid4())[:8]
    split=initiate_split_payment(email=d.get("email"),amount=float(d.get("amount",1000)),product=d.get("product","Blueprint"))
    save_order({"id":oid,"product":d.get("product"),"email":d.get("email"),"amount":d.get("amount"),"hq":round(float(d.get("amount",1000))*0.3,2),"reserve":"held_by_paystack_7_days","created":str(datetime.datetime.now())})
    return jsonify({"order_id":oid,"split":split})

@app.route("/api/paystack/subaccount", methods=["POST"])
def sub():
    d=request.json or {}; return jsonify(create_subaccount(d.get("business_name"),d.get("bank_code"),d.get("account_number"),70))

@app.route("/api/orders")
def orders(): return jsonify(list_orders())

@app.route("/api/health")
def health(): return jsonify({"status":"ok","reserve_holder":"Paystack","split":"30% HQ / 70% Seller Personal"})

if __name__=="__main__": app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)), debug=True)
