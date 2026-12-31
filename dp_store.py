"""Divine Planet storefront. Catalog prices are whole INR, provider amounts are paise."""
import hashlib,hmac,json,os,re,secrets
from pathlib import Path
from flask import Blueprint,request,jsonify,render_template,session,abort,redirect
from itsdangerous import URLSafeTimedSerializer,BadData
import requests

shop=Blueprint("dp_gems",__name__,url_prefix="/shop")
def products():
    rows=json.loads(Path(__file__).with_name("products.json").read_text(encoding="utf-8-sig"))
    if not isinstance(rows,list): raise ValueError("Expected a product list")
    catalog={}
    for row in rows:
        pid=row["id"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}",pid) or pid in catalog: raise ValueError("Invalid or duplicate ID")
        price=int(row["price"])
        if price<=0 or str(price)!=str(row["price"]): raise ValueError("Use whole rupees")
        catalog[pid]=dict(id=pid,name=str(row["name"]),price=price,desc=str(row.get("desc") or ""),
          image=str(row.get("image") or ""),color=str(row.get("color") or ""),available=row.get("available",True) is not False and row.get("stock",1)!=0)
    return catalog

def keys():
    return tuple(os.getenv(k,"").strip() for k in ("RAZORPAY_KEY_ID","RAZORPAY_KEY_SECRET","SECRET_KEY"))
def enabled():
    key,secret,sk=keys()
    return bool(key and secret and len(sk)>=32 and (key.startswith("rzp_test_") or
      key.startswith("rzp_live_")))

@shop.after_request
def no_store(resp):
    resp.headers['Cache-Control']='private, no-store'
    return resp

@shop.get("/")
def index():
    token=session.setdefault("dp_store_token",secrets.token_urlsafe(24)) if enabled() else ""
    return render_template("dp_gems.html",items=list(products().values()),csrf=token,
       mode=("test" if keys()[0].startswith("rzp_test_") else "live") if enabled() else "browse")

@shop.get("/cart")
@shop.get("/checkout")
def old_cart():return redirect("/shop/#cart")

def payload():
    if not enabled():abort(503)
    if not session.get("dp_store_token") or request.headers.get("X-DP-Token")!=session["dp_store_token"]:abort(403)
    body=request.get_json()
    if not isinstance(body,dict):abort(400)
    return body

def signer():return URLSafeTimedSerializer(keys()[2],salt="dp-store-order-v1")

@shop.post("/create-order")
def order():
    data=payload()
    customer={}
    for k,size in (("name",90),("phone",16),("address",240)):
        s=data.get(k)
        if not isinstance(s,str) or not s.strip() or len(s)>size:return jsonify(error="details"),400
        customer[k]=s.strip()
    if not re.fullmatch(r"(?:\+91)?[6-9][0-9]{9}",customer["phone"]) or not re.search(r"\b[1-9][0-9]{5}\b",customer["address"]):return jsonify(error="details"),400
    cart=data.get("cart")
    if not isinstance(cart,dict) or not 1<=len(cart)<=12:return jsonify(error="cart"),400
    rows=products()
    amount=0
    notes=dict(customer)
    for n,(pid,q) in enumerate(cart.items()):
        if pid not in rows or not rows[pid]["available"] or type(q)!=int or not 1<=q<=10:return jsonify(error="cart"),400
        price=rows[pid]["price"]
        amount+=price*q*100
        notes["item_"+str(n+1)]=f"{pid} x {q} @ INR {price}"
    if data.get("amount")!=amount:return jsonify(error="changed"),409
    key,secret,_=keys()
    try:
        r=requests.post("https://api.razorpay.com/v1/orders",auth=(key,secret),
          json=dict(amount=amount,currency="INR",receipt="dp_"+secrets.token_hex(12),notes=notes),timeout=15)
        r.raise_for_status()
        o=r.json()
        if o["amount"]!=amount or o["currency"]!="INR" or not re.fullmatch(r"order_[A-Za-z0-9]+",o["id"]):raise ValueError()
    except (requests.RequestException,KeyError,ValueError,TypeError):return jsonify(error="failed"),502
    receipt=signer().dumps([o["id"],amount,session["dp_store_token"]])
    return jsonify(order_id=o["id"],amount=amount,key=key,receipt=receipt)

@shop.post("/verify")
def verify():
    data=payload()
    key,secret,_=keys()
    pid=data.get("razorpay_payment_id")
    sig=data.get("razorpay_signature")
    try:
        oid,amount,token=signer().loads(str(data.get("receipt","")),max_age=86400)
    except (BadData,ValueError,TypeError):abort(400)
    if token!=session["dp_store_token"] or oid!=data.get("razorpay_order_id"):abort(400)
    if not re.fullmatch(r"pay_[a-zA-Z0-9]+",str(pid)) or not re.fullmatch(r"[a-f0-9]{64}",str(sig)):abort(400)
    expected=hmac.new(secret.encode(),f"{oid}|{pid}".encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,sig):abort(400)
    try:
        r=requests.get("https://api.razorpay.com/v1/payments/"+pid,auth=(key,secret),timeout=12)
        r.raise_for_status()
        payment=r.json()
        if payment["order_id"]!=oid or payment["id"]!=pid or payment["amount"]!=amount or payment["currency"]!="INR":abort(400)
        if payment["status"]!="captured":return jsonify(error="pending"),409
    except (requests.RequestException,KeyError,ValueError,TypeError):return jsonify(error="pending"),502
    return jsonify(ok=True,order_id=oid)

def configure_legacy_server():
    """Expose the older site's response conventions through Flask for Gunicorn."""
    import devserver
    from flask import Flask,Response
    def make_app():
        app=Flask("app",root_path=str(Path(__file__).resolve().parent))
        app.config["MAX_CONTENT_LENGTH"]=256*1024
        return app
    def as_json(data=None,status=200,**kw):
        response=jsonify(kw if data is None else data)
        response.status_code=status
        return response
    devserver.App=make_app
    devserver.Blueprint=Blueprint
    devserver.request=request
    devserver.html=lambda text,status=200:Response(text,status=status,mimetype="text/html")
    devserver.jsonify=as_json


# DP-GEM-GUIDE
@shop.get("/gem-stock")
def dp_gem_stock():
    return jsonify([pid for pid,p in products().items() if p["available"]])
