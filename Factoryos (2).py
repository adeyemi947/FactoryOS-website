"""
FACTORYOS BACKEND — SINGLE FILE
Owner: Exousia Partners Contracting Nigeria Limited
Product: FactoryOS — FactoryOS is a product/platform owned by Exousia Partners
Contact: adeyemiolatayomichaelng@gmail.com | +2349050883301
Address: Fourth Floor, Mulliner Towers, Alfred Rewane Street, Ikoyi, Lagos, Nigeria
         + 8 The Green, Dover, DE 19901, USA

KEY RULES — DO NOT CHANGE:
1. Sellers are paid to THEIR PERSONAL accounts via Paystack Subaccounts.
   FactoryOS NEVER holds seller money.
2. Split at checkout by Paystack: 30% HQ -> PROVIDUS 9608194562
   70% Seller -> Seller Personal Account (Subaccount)
   With Affiliate: Seller $250, L1 $300, L2 $100, L3 $50 (all to personal accounts)
3. 10% Reserve: HELD BY PAYSTACK for 7 days, released by Paystack.
   FactoryOS does NOT hold, control, or release it. FactoryOS only DISPLAYS status.
4. Refund window is separate from reserve: T-Shirt 7d / Course 14d / Blueprint 30d

Run: pip install -r requirements.txt && python app.py
Env: PAYSTACK_SECRET_KEY, PAYSTACK_SPLIT_CODE
"""

import os
import json
import uuid
import datetime
import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# ================= CONFIG =================
app = Flask(__name__)
CORS(app)

PAYSTACK_SECRET_KEY = os.environ.get("PAYSTACK_SECRET_KEY", "")
PAYSTACK_SPLIT_CODE = os.environ.get("PAYSTACK_SPLIT_CODE", "")
PAYSTACK_BASE = "https://api.paystack.co"

HQ_BANK = "PROVIDUS 9608194562"  # FactoryOS HQ — receives ONLY 30%
HQ_SHARE = 0.30
SELLER_SHARE = 0.70

# Frontend is in ../frontend/ if you use frontend/ folder,
# or in same folder if you use single-file index.html in root.
# This backend tries both.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
if not os.path.exists(FRONTEND_DIR):
    FRONTEND_DIR = BASE_DIR

DB_FILE = os.path.join(BASE_DIR, "orders.json")
SELLERS_FILE = os.path.join(BASE_DIR, "sellers.json")

# ================= PRODUCTS =================
# 500 V16 = 5,000 products. These 6 are featured. Add more here.
# Each product: id, name, price (USD), category, v16, seller_id
PRODUCTS = [
    {"id": 1, "name": "Dog Training Blueprint", "price": 1000, "category": "Blueprint", "v16": "V16-001 Dog Training", "seller": "Ada — Dog Training Store", "seller_id": "seller_ada", "rating": 4.9, "stock": 999},
    {"id": 2, "name": "Finance Blueprint", "price": 1000, "category": "Blueprint", "v16": "V16-002 Finance", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.9, "stock": 999},
    {"id": 3, "name": "Fitness Course", "price": 100, "category": "Course", "v16": "V16-003 Fitness", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.8, "stock": 999},
    {"id": 4, "name": "Dog T-Shirt", "price": 30, "category": "Merch", "v16": "V16-001 Dog Training", "seller": "Ada — Dog Training Store", "seller_id": "seller_ada", "rating": 4.9, "stock": 100},
    {"id": 5, "name": "Finance Course", "price": 100, "category": "Course", "v16": "V16-002 Finance", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.8, "stock": 999},
    {"id": 6, "name": "Fitness Blueprint", "price": 1000, "category": "Blueprint", "v16": "V16-003 Fitness", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.9, "stock": 999},
    {"id": 7, "name": "Marketing Blueprint", "price": 1000, "category": "Blueprint", "v16": "V16-004 Marketing", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.9, "stock": 999},
    {"id": 8, "name": "Photography Blueprint", "price": 150, "category": "Course", "v16": "V16-005 Photography", "seller": "FactoryOS HQ Store", "seller_id": "seller_hq", "rating": 4.7, "stock": 999},
]

# ================= DATABASE (JSON — No Postgres needed for start) =================
def _load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r") as f:
            return json.load(f)
    except:
        return default

def _save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return data

def save_order(order):
    rows = _load_json(DB_FILE, [])
    rows.append(order)
    _save_json(DB_FILE, rows)
    return order

def list_orders():
    return _load_json(DB_FILE, [])

def save_seller(seller):
    rows = _load_json(SELLERS_FILE, [])
    rows.append(seller)
    _save_json(SELLERS_FILE, rows)
    return seller

def list_sellers():
    return _load_json(SELLERS_FILE, [])

# ================= PAYSTACK HELPERS =================
def paystack_headers():
    return {"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}", "Content-Type": "application/json"}

def create_subaccount(business_name, bank_code, account_number, percentage_charge=70):
    """
    Seller onboarding: Seller provides THEIR bank + BVN.
    This creates a Paystack Subaccount so seller gets paid to PERSONAL account.
    """
    if not PAYSTACK_SECRET_KEY:
        return {
            "status": True, "demo": True,
            "subaccount_code": "ACCT_demo_" + str(uuid.uuid4())[:6],
            "business_name": business_name,
            "percentage_charge": percentage_charge,
            "message": "DEMO: In LIVE mode this creates a Paystack Subaccount for the seller's personal bank. Seller gets 70% directly."
        }
    try:
        r = requests.post(
            f"{PAYSTACK_BASE}/subaccount",
            json={"business_name": business_name, "bank_code": bank_code, "account_number": account_number, "percentage_charge": percentage_charge},
            headers=paystack_headers(), timeout=20
        )
        return r.json()
    except Exception as e:
        return {"status": False, "error": str(e)}

def initiate_split_payment(email, amount, product, subaccount_code=None):
    """
    Initiate Paystack transaction with Split.
    Paystack splits at checkout: 30% HQ, 70% Seller Subaccount.
    """
    hq = round(amount * HQ_SHARE, 2)
    seller = round(amount * SELLER_SHARE, 2)
    if not PAYSTACK_SECRET_KEY:
        return {
            "demo": True,
            "checkout_url": "https://checkout.paystack.com/demo",
            "authorization_url": "https://checkout.paystack.com/demo",
            "split": {
                "hq": hq, "hq_to": HQ_BANK + " (FactoryOS HQ)",
                "seller": seller, "seller_to": "Seller Personal Account (Paystack Subaccount)",
                "reserve": "10% held by Paystack for 7 days, NOT by FactoryOS"
            },
            "message": "DEMO: In LIVE mode this opens Paystack Checkout with Split Code."
        }
    try:
        payload = {"email": email, "amount": int(amount * 100), "metadata": {"product": product}}
        if PAYSTACK_SPLIT_CODE:
            payload["split_code"] = PAYSTACK_SPLIT_CODE
        if subaccount_code:
            payload["subaccount"] = subaccount_code
        r = requests.post(f"{PAYSTACK_BASE}/transaction/initialize", json=payload, headers=paystack_headers(), timeout=20)
        return r.json()
    except Exception as e:
        return {"status": False, "error": str(e)}

def get_reserve_status(order_id):
    """10% Reserve is HELD BY PAYSTACK. FactoryOS only displays."""
    return {
        "order_id": order_id,
        "reserve_percent": 10,
        "reserve_days": 7,
        "held_by": "Paystack",
        "controlled_by_factoryos": False,
        "released_by": "Paystack",
        "status": "Paystack holds and releases after 7 days. FactoryOS only displays status.",
        "payout_schedule": "T+1: 90% paid Day 2 + 10% reserve released Day 8 by Paystack"
    }

# ================= SPLIT CALCULATION =================
def calculate_split(price, has_affiliate=False):
    price = float(price)
    hq = round(price * HQ_SHARE, 2)
    seller_pool = round(price - hq, 2)
    if not has_affiliate:
        return {
            "price": price,
            "hq": hq, "hq_to": HQ_BANK + " (FactoryOS HQ)",
            "seller": seller_pool, "seller_to": "Seller Personal Account (Paystack Subaccount)",
            "affiliate": None,
            "reserve_note": "10% reserve held by Paystack for 7 days, NOT by FactoryOS",
            "payout_note": "FactoryOS never holds seller money. Paystack sends 70% directly to seller."
        }
    # With affiliate: from $1000 example — Seller $250, L1 $300, L2 $100, L3 $50
    # Scale proportionally for other prices
    ratio = price / 1000.0
    return {
        "price": price,
        "hq": hq, "hq_to": HQ_BANK + " (FactoryOS HQ)",
        "seller": round(250 * ratio, 2), "seller_to": "Seller Personal Account",
        "affiliate": {"L1": round(300 * ratio, 2), "L2": round(100 * ratio, 2), "L3": round(50 * ratio, 2), "note": "All affiliates paid to their personal accounts via Subaccounts"},
        "reserve_note": "10% reserve held by Paystack for 7 days, NOT by FactoryOS"
    }

# ================= FRONTEND =================
@app.route("/")
def home():
    # Serve single-file index.html if it is in same folder, else frontend/index.html
    if os.path.exists(os.path.join(FRONTEND_DIR, "index.html")):
        return send_from_directory(FRONTEND_DIR, "index.html")
    return jsonify({"message": "FactoryOS Backend is running. Frontend index.html not found. Put index.html in backend/ or frontend/ folder.", "api": "/api/products"})

@app.route("/<path:path>")
def static_files(path):
    # Don't hijack /api/ routes
    if path.startswith("api/"):
        return jsonify({"error": "Not found"}), 404
    full = os.path.join(FRONTEND_DIR, path)
    if os.path.exists(full):
        return send_from_directory(FRONTEND_DIR, path)
    return jsonify({"error": "File not found: " + path}), 404

# ================= API: PRODUCTS =================
@app.route("/api/products", methods=["GET"])
def api_products():
    # Optional: ?category=Blueprint&search=dog
    cat = request.args.get("category", "")
    q = request.args.get("search", "").lower()
    out = PRODUCTS
    if cat:
        out = [p for p in out if p["category"].lower() == cat.lower()]
    if q:
        out = [p for p in out if q in p["name"].lower() or q in p["category"].lower()]
    return jsonify(out)

@app.route("/api/products/<int:product_id>", methods=["GET"])
def api_product_one(product_id):
    for p in PRODUCTS:
        if p["id"] == product_id:
            return jsonify(p)
    return jsonify({"error": "Product not found"}), 404

# ================= API: SPLIT =================
@app.route("/api/split/calculate", methods=["POST"])
def api_split():
    d = request.json or {}
    price = float(d.get("price", 1000))
    has_aff = d.get("has_affiliate", False)
    return jsonify(calculate_split(price, has_aff))

# ================= API: PAYSTACK =================
@app.route("/api/paystack/initiate", methods=["POST"])
def api_paystack_initiate():
    d = request.json or {}
    email = d.get("email", "")
    product_name = d.get("product", "Blueprint")
    amount = float(d.get("amount", 1000))
    has_aff = d.get("has_affiliate", False)
    sub_code = d.get("subaccount_code")

    if not email or "@" not in email:
        return jsonify({"error": "Valid buyer email required"}), 400

    order_id = str(uuid.uuid4())[:8]
    split = calculate_split(amount, has_aff)
    pay = initiate_split_payment(email=email, amount=amount, product=product_name, subaccount_code=sub_code)

    order = {
        "id": order_id,
        "product": product_name,
        "email": email,
        "amount": amount,
        "hq": split["hq"],
        "seller": split["seller"],
        "affiliate": split.get("affiliate"),
        "has_affiliate": has_aff,
        "status": "pending_paystack",
        "reserve": "held_by_paystack_7_days",
        "reserve_holder": "Paystack",
        "paystack": pay,
        "created": str(datetime.datetime.now())
    }
    save_order(order)
    return jsonify({"order_id": order_id, "order": order, "checkout": pay, "message": "Paystack will split at checkout: 30% HQ, 70% Seller Personal Account. 10% reserve held by Paystack."})

@app.route("/api/paystack/subaccount", methods=["POST"])
def api_subaccount():
    """
    Seller creates Subaccount with THEIR bank + BVN.
    Body: {business_name, bank_code, account_number, percentage_charge:70}
    """
    d = request.json or {}
    result = create_subaccount(
        business_name=d.get("business_name", ""),
        bank_code=d.get("bank_code", ""),
        account_number=d.get("account_number", ""),
        percentage_charge=int(d.get("percentage_charge", 70))
    )
    # Save seller record locally (not bank details — only business name + subaccount code)
    if result.get("status") or result.get("demo"):
        save_seller({
            "business_name": d.get("business_name"),
            "subaccount_code": result.get("subaccount_code") or result.get("data", {}).get("subaccount_code"),
            "percentage_charge": 70,
            "created": str(datetime.datetime.now())
        })
    return jsonify(result)

@app.route("/api/paystack/verify/<reference>", methods=["GET"])
def api_verify(reference):
    if not PAYSTACK_SECRET_KEY:
        return jsonify({"demo": True, "reference": reference, "status": "success (demo)", "message": "In LIVE mode this calls Paystack /transaction/verify to confirm payment."})
    try:
        r = requests.get(f"{PAYSTACK_BASE}/transaction/verify/{reference}", headers=paystack_headers(), timeout=20)
        return jsonify(r.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/reserve/<order_id>", methods=["GET"])
def api_reserve(order_id):
    return jsonify(get_reserve_status(order_id))

# ================= API: ORDERS & SELLERS =================
@app.route("/api/orders", methods=["GET"])
def api_orders():
    return jsonify(list_orders())

@app.route("/api/orders/<order_id>", methods=["GET"])
def api_order_one(order_id):
    for o in list_orders():
        if o["id"] == order_id:
            return jsonify(o)
    return jsonify({"error": "Order not found"}), 404

@app.route("/api/sellers", methods=["GET"])
def api_sellers():
    return jsonify(list_sellers())

@app.route("/api/seller/dashboard", methods=["GET"])
def api_seller_dashboard():
    """Demo dashboard for Ada — Dog Training Store. In LIVE, filter by seller_id from auth."""
    orders = [o for o in list_orders() if "Dog" in str(o.get("product", ""))]
    total_seller = sum(float(o.get("seller", 0)) for o in orders)
    return jsonify({
        "seller": "Ada — Dog Training Store",
        "store_url": "factoryos.com/store/ada",
        "balance_pending_T1": 700,
        "total_seller_earnings_demo": total_seller,
        "payouts": [{"order": "#1001", "product": "Dog Training Blueprint", "split": "HQ $300 / Seller $700", "payout_to": "Seller GTB ****1234 (Personal Account)", "status": "Pending T+1"}],
        "sales_last_7_days": [120, 200, 150, 300, 250, 400, 700],
        "reserve_note": "10% reserve held by Paystack, not by FactoryOS",
        "buttons": ["My Store", "My Products", "My Payouts"]
    })

# ================= API: HEALTH / INFO =================
@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "status": "ok",
        "service": "FactoryOS Backend — Single File",
        "owner": "Exousia Partners Contracting Nigeria Limited",
        "product": "FactoryOS",
        "split": "30% HQ to PROVIDUS 9608194562 / 70% Seller Personal Account",
        "reserve_holder": "Paystack",
        "reserve_days": 7,
        "paystack_live": bool(PAYSTACK_SECRET_KEY),
        "products_count": len(PRODUCTS),
        "frontend_dir": FRONTEND_DIR
    })

@app.route("/api/info", methods=["GET"])
def api_info():
    return jsonify({
        "business": "Exousia Partners Contracting Nigeria Limited",
        "platform": "FactoryOS — subscription-based e-commerce platform for engineering and digital products",
        "relationship": "Exousia Partners is the parent company/owner. FactoryOS is the digital product/platform built by Exousia to sell its services and digital products and to host seller stores.",
        "contact": "adeyemiolatayomichaelng@gmail.com | +2349050883301",
        "address": "Fourth Floor, Mulliner Towers, Alfred Rewane Street, Ikoyi, Lagos, Nigeria + 8 The Green, Dover, DE 19901, USA",
        "refund": "T-Shirt 7 days | Course 14 days | Blueprint 30 days | Subscription 7 days",
        "payment": "Secured by Paystack | T+1 90% Day 2 + 10% Reserve 7 days (Held by Paystack)",
        "website": "https://factoryos.com"
    })

# ================= RUN =================
if __name__ == "__main__":
    print("=" * 60)
    print("FACTORYOS BACKEND — SINGLE FILE")
    print(f"Frontend: {FRONTEND_DIR}")
    print(f"HQ: 30% -> {HQ_BANK}")
    print(f"Seller: 70% -> Personal Account via Paystack Subaccount")
    print(f"Reserve: 10% held by Paystack 7 days, NOT by FactoryOS")
    print(f"Paystack LIVE: {bool(PAYSTACK_SECRET_KEY)}")
    print("Open: http://localhost:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)