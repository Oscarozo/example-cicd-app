import os
import random
import time
import uuid
import zlib
from pathlib import Path

import newrelic.agent
from flask import Flask, Response, jsonify, render_template_string, request, session

app = Flask(__name__)

# Signs the session cookie, which holds the user and the cart. Nothing is stored on the server, so any
# worker or pod can answer any request. The default is public: fine for a demo, never for real users.
app.secret_key = os.environ.get("SECRET_KEY", "demo-only")

# Make checkout fail or slow down on purpose, to test alerts and service levels.
CHECKOUT_ERROR_RATE = float(os.environ.get("CHECKOUT_ERROR_RATE", "0"))  # 0 = never fails, 1 = always fails
CHECKOUT_DELAY_MS = int(os.environ.get("CHECKOUT_DELAY_MS", "0"))

VERSION_FILE = Path(__file__).parent / "version.txt"

USERS = {"demo": "demo"}
MAX_QUANTITY = 10
PRODUCTS = {
    1: {"id": 1, "name": "Coffee mug", "price_cents": 1200},
    2: {"id": 2, "name": "T-shirt", "price_cents": 2500},
    3: {"id": 3, "name": "Backpack", "price_cents": 6900},
    4: {"id": 4, "name": "Headphones", "price_cents": 12900},
}

VERSION_PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ version }}</title>
<style>
  body { margin: 0; min-height: 100vh; display: grid; place-content: center; text-align: center;
         font-family: system-ui, sans-serif; color: white; background: hsl({{ hue }} 60% 30%); }
  h1 { font-size: clamp(2rem, 8vw, 5rem); margin: 0; }
</style>
<h1>{{ version }}</h1>
<p>The background color changes with every release.</p>
</html>
"""


class PaymentError(Exception):
    """The simulated payment provider failed."""


def error(message, status):
    return jsonify(error=message), status


def json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def cart_summary():
    items = [
        {**PRODUCTS[int(product_id)], "quantity": quantity}
        for product_id, quantity in session.get("cart", {}).items()
        if int(product_id) in PRODUCTS
    ]
    return {"items": items, "total_cents": sum(i["price_cents"] * i["quantity"] for i in items)}


def charge_customer():
    time.sleep(CHECKOUT_DELAY_MS / 1000)
    if random.random() < CHECKOUT_ERROR_RATE:
        raise PaymentError("payment provider unavailable")


@app.after_request
def name_transaction(response):
    # Show "POST /checkout" in New Relic instead of the Python function name. It has to run after the request,
    # because the agent sets its own name when the function is called. Does nothing when the agent isn't running.
    if request.url_rule:
        newrelic.agent.set_transaction_name(f"{request.method} {request.url_rule.rule}", group="Shop")
    return response


@app.get("/healthz")
def get_health():
    # Probes and load balancer checks would hide the real traffic and inflate the success rate.
    newrelic.agent.ignore_transaction()
    return Response("OK", mimetype="text/plain")


@app.get("/version")
def get_version():
    try:
        data = VERSION_FILE.read_text()
    except OSError as err:
        return Response(f"Error reading file: {err}", status=500, mimetype="text/plain")
    # Browsers ask for HTML and get a colored page. curl and scripts get plain text.
    if request.accept_mimetypes.best_match(["text/plain", "text/html"]) == "text/html":
        response = Response(render_template_string(VERSION_PAGE, version=data.strip(), hue=zlib.crc32(data.encode()) % 360))
    else:
        response = Response(data, mimetype="text/plain")
    response.vary.add("Accept")
    return response


@app.post("/login")
def login():
    body = json_body()
    username, password = body.get("username"), body.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return error("username and password are required", 400)
    if USERS.get(username) != password:
        return error("wrong username or password", 401)
    session["user"] = username
    return jsonify(user=username)


@app.get("/products")
def list_products():
    return jsonify(products=list(PRODUCTS.values()))


@app.get("/products/<int:product_id>")
def get_product(product_id):
    if product_id not in PRODUCTS:
        return error("product not found", 404)
    return jsonify(PRODUCTS[product_id])


@app.get("/cart")
def get_cart():
    return jsonify(cart_summary())


@app.post("/cart")
def add_to_cart():
    body = json_body()
    product_id, quantity = body.get("product_id"), body.get("quantity", 1)
    if type(product_id) is not int or type(quantity) is not int or quantity < 1:
        return error("product_id and a quantity of at least 1 are required", 400)
    if product_id not in PRODUCTS:
        return error("product not found", 404)
    cart = session.get("cart", {})
    key = str(product_id)  # the session is stored as JSON, where keys are always strings
    if cart.get(key, 0) + quantity > MAX_QUANTITY:
        return error(f"at most {MAX_QUANTITY} of each product", 409)
    session["cart"] = {**cart, key: cart.get(key, 0) + quantity}
    return jsonify(cart_summary()), 201


@app.post("/checkout")
def checkout():
    if "user" not in session:
        return error("log in first", 401)
    cart = cart_summary()
    if not cart["items"]:
        return error("the cart is empty", 400)
    # A PaymentError isn't caught on purpose: it becomes a 500, and monitoring records it as an error.
    charge_customer()
    session.pop("cart")
    return jsonify(order_id=str(uuid.uuid4()), **cart), 201


if __name__ == "__main__":
    # Local development only; the container runs gunicorn.
    print("Server starting on :8080")
    app.run(host="0.0.0.0", port=8080)
