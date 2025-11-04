import os
import uuid
from typing import List, Tuple

from flask import Flask, jsonify, request, send_from_directory
import midtransclient
from midtransclient.http_client import MidtransAPIError


app = Flask(__name__, static_folder="static", static_url_path="")


PRODUCTS = [
    {
        "id": "coffee-beans",
        "name": "Premium Coffee Beans",
        "price": 150000,
        "currency": "IDR",
        "description": "Single-origin arabica beans, 500g bag.",
    },
    {
        "id": "tea-set",
        "name": "Handcrafted Tea Set",
        "price": 275000,
        "currency": "IDR",
        "description": "Ceramic teapot with two cups.",
    },
    {
        "id": "chocolate-box",
        "name": "Artisanal Chocolate Box",
        "price": 95000,
        "currency": "IDR",
        "description": "Box of 12 assorted pralines.",
    },
]


class ConfigurationError(RuntimeError):
    """Raised when required Midtrans configuration is missing."""


def _get_midtrans_client() -> Tuple[midtransclient.Snap, str]:
    server_key = os.getenv("MIDTRANS_SERVER_KEY")
    client_key = os.getenv("MIDTRANS_CLIENT_KEY")
    is_production = os.getenv("MIDTRANS_IS_PRODUCTION", "false").lower() == "true"

    if not server_key or not client_key:
        raise ConfigurationError(
            "MIDTRANS_SERVER_KEY and MIDTRANS_CLIENT_KEY environment variables must be set."
        )

    snap = midtransclient.Snap(
        is_production=is_production,
        server_key=server_key,
        client_key=client_key,
    )
    return snap, client_key


def _normalise_items(raw_items: List[dict]) -> List[dict]:
    normalised = []
    for item in raw_items:
        try:
            item_id = item["id"]
            name = item["name"]
            price = int(item["price"])
            quantity = int(item.get("quantity", 1))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Invalid item payload") from exc

        if price <= 0 or quantity <= 0:
            raise ValueError("Item price and quantity must be positive integers.")

        normalised.append(
            {
                "id": item_id,
                "price": price,
                "quantity": quantity,
                "name": name,
            }
        )
    return normalised


@app.route("/")
def index() -> "flask.Response":
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/products")
def list_products():
    return jsonify({"products": PRODUCTS})


@app.get("/api/config")
def midtrans_config():
    try:
        _, client_key = _get_midtrans_client()
    except ConfigurationError as exc:
        return jsonify({"error": str(exc)}), 500
    return jsonify({"clientKey": client_key})


@app.post("/api/checkout")
def checkout():
    json_payload = request.get_json(silent=True)
    if not json_payload:
        return jsonify({"error": "Invalid JSON payload."}), 400

    items = json_payload.get("items", [])
    customer = json_payload.get("customer", {})

    if not items:
        return jsonify({"error": "Cart is empty."}), 400

    try:
        normalised_items = _normalise_items(items)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        first_name = customer["first_name"]
        email = customer["email"]
    except KeyError:
        return jsonify({"error": "Customer first_name and email are required."}), 400

    last_name = customer.get("last_name", "")
    phone = customer.get("phone", "")

    gross_amount = sum(item["price"] * item["quantity"] for item in normalised_items)
    order_id = json_payload.get("order_id") or f"ORDER-{uuid.uuid4().hex[:12].upper()}"

    transaction_details = {
        "order_id": order_id,
        "gross_amount": gross_amount,
    }

    customer_details = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone,
    }

    try:
        snap_client, _ = _get_midtrans_client()
        transaction = snap_client.create_transaction(
            {
                "transaction_details": transaction_details,
                "item_details": normalised_items,
                "customer_details": customer_details,
            }
        )
    except ConfigurationError as exc:
        return jsonify({"error": str(exc)}), 500
    except MidtransAPIError as exc:
        return (
            jsonify(
                {
                    "error": "Midtrans API error.",
                    "details": getattr(exc, "message", str(exc)),
                }
            ),
            502,
        )
    except Exception as exc:  # noqa: broad-except
        return jsonify({"error": "Unexpected error during checkout.", "details": str(exc)}), 500

    return jsonify(
        {
            "orderId": order_id,
            "grossAmount": gross_amount,
            "token": transaction.get("token"),
            "redirectUrl": transaction.get("redirect_url"),
        }
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(debug=True, host="0.0.0.0", port=port)
