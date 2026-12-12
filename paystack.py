
# Paystack Split: Sellers to PERSONAL accounts via Subaccounts.
# 30% HQ to PROVIDUS 9608194562, 70% to Seller. 10% Reserve held by Paystack, NOT FactoryOS.
import os, requests
SECRET=os.environ.get("PAYSTACK_SECRET_KEY","")
BASE="https://api.paystack.co"
def create_subaccount(business_name,bank_code,account_number,percentage_charge=70):
    if not SECRET: return {"status":True,"demo":True,"subaccount_code":"ACCT_demo","message":"Demo: LIVE creates Paystack Subaccount for seller personal account"}
    r=requests.post(f"{BASE}/subaccount",json={"business_name":business_name,"bank_code":bank_code,"account_number":account_number,"percentage_charge":percentage_charge},headers={"Authorization":f"Bearer {SECRET}"},timeout=20); return r.json()
def initiate_split_payment(email,amount,product):
    if not SECRET: return {"demo":True,"checkout_url":"https://checkout.paystack.com/demo","split":{"hq":round(amount*0.30,2),"seller":round(amount*0.70,2),"reserve":"10% held by Paystack 7 days"}}
    r=requests.post(f"{BASE}/transaction/initialize",json={"email":email,"amount":int(amount*100),"split_code":os.environ.get("PAYSTACK_SPLIT_CODE","")},headers={"Authorization":f"Bearer {SECRET}"},timeout=20); return r.json()
def get_reserve_status(order_id): return {"order_id":order_id,"reserve":10,"days":7,"held_by":"Paystack","controlled_by_factoryos":False}
