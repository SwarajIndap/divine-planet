import os, json, hmac, hashlib, requests
from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify

shop = Blueprint("SHOWROOM", __name__, url_prefix="/shop")
BASE = os.path.dirname(os.path.abspath(__file__))

def load_products():
    with open(os.path.join(BASE, "products.json"), encoding="utf-8") as f:
        return json.load(f)

def get_product(pid):
    for p in load_products():
        if p["id"] == pid:
            return p
    return None

def cart_items():
    items, total = [], 0
    for pid, qty in session.get("cart", {}).items():
        p = get_product(pid)
        if p:
            line = int(p["price"]) * qty
            total += line
            items.append({"p": p, "qty": qty, "line": line})
    return items, total

@shop.context_processor
def inject_count():
    return {"cart_count": sum(session.get("cart", {}).values())}

@shop.route("/")
def index():
    return render_template("shop/index.html", products=load_products())

@shop.route("/add/<pid>", methods=["POST"])
def add(pid):
    if get_product(pid):
        cart = session.get("cart", {})
        cart[pid] = cart.get(pid, 0) + 1
        session["cart"] = cart
    return redirect(request.referrer or url_for("shop.index"))

@shop.route("/remove/<pid>", methods=["POST"])
def remove(pid):
    cart = session.get("cart", {})
    cart.pop(pid, None)
    session["cart"] = cart
    return redirect(url_for("shop.cart"))

@shop.route("/cart")
def cart():
    items, total = cart_items()
    return render_template("shop/cart.html", items=items, total=total)

@shop.route("/checkout")
def checkout():
    items, total = cart_items()
    if not items:
        return redirect(url_for("shop.index"))
    return render_template("shop/checkout.html", items=items, total=total)

@shop.route("/create-order", methods=["POST"])
def create_order():
    items, total = cart_items()
    d = request.get_json(force=True)
    if not items or total <= 0:
        return jsonify(error="Your cart is empty")
    if not (d.get("name") and d.get("phone") and d.get("address")):
        return jsonify(error="Please fill all fields")
    key = os.environ.get("RAZORPAY_KEY_ID", "")
    secret = os.environ.get("RAZORPAY_KEY_SECRET", "")
    if not key or not secret:
        return jsonify(error="Payment is not set up yet")
    summary = ", ".join("%s x%d" % (i["p"]["name"], i["qty"]) for i in items)
    r = requests.post(
        "https://api.razorpay.com/v1/orders",
        auth=(key, secret),
        json={
            "amount": total * 100,
            "currency": "INR",
            "receipt": "dp_" + hashlib.md5(os.urandom(8)).hexdigest()[:10],
            "notes": {
                "name": d["name"][:200],
                "phone": d["phone"][:50],
                "address": d["address"][:250],
                "items": summary[:250],
            },
        },
        timeout=20,
    )
    if r.status_code != 200:
        return jsonify(error="Could not start payment. Try again.")
    return jsonify(order_id=r.json()["id"], amount=total * 100, key=key)

@shop.route("/verify", methods=["POST"])
def verify():
    d = request.get_json(force=True)
    secret = os.environ.get("RAZORPAY_KEY_SECRET", "")
    msg = "%s|%s" % (d.get("razorpay_order_id", ""), d.get("razorpay_payment_id", ""))
    good = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    if hmac.compare_digest(good, d.get("razorpay_signature", "")):
        session["cart"] = {}
        return jsonify(ok=True)
    return jsonify(ok=False)

@shop.route("/success")
def success():
    return render_template("shop/success.html")