# Simple E-commerce Demo

Lightweight e-commerce example built with Flask and Midtrans Snap payments. Products are hard-coded for demonstration and the frontend is a single HTML page served by the Flask app.

## Features

- Product catalogue endpoint (`/api/products`) consumed by the vanilla JS frontend.
- Cart + checkout form in `static/index.html`.
- Midtrans Snap transaction creation via `midtransclient==1.0.6`.
- Environment-driven configuration so you can toggle between sandbox and production keys without code changes.

## Prerequisites

- Python 3.10+ (the repo uses 3.12 via `python3` on macOS).
- Midtrans API credentials:
  - `MIDTRANS_SERVER_KEY`
  - `MIDTRANS_CLIENT_KEY`
- (Optional) Set `MIDTRANS_IS_PRODUCTION=true` to hit production instead of sandbox.

## Getting Started

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export MIDTRANS_SERVER_KEY=SB-Mid-server-xxxxxxxxxx
export MIDTRANS_CLIENT_KEY=SB-Mid-client-xxxxxxxxxx
python app.py
```

- The server listens on port `5000` by default (`PORT` env var overrides it).
- Navigate to http://localhost:5000 to use the demo storefront.

## Endpoints

| Method | Path | Description |
| ------ | ---- | ----------- |
| `GET` | `/` | Serves `static/index.html`. |
| `GET` | `/api/products` | Returns the hard-coded product list. |
| `GET` | `/api/config` | Supplies the Midtrans client key for the frontend. |
| `POST` | `/api/checkout` | Creates a Midtrans Snap transaction for the provided cart. |

`POST /api/checkout` expects JSON:

```json
{
  "customer": {
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane@example.com",
    "phone": "+62 812-3456-7890"
  },
  "items": [
    { "id": "coffee-beans", "name": "Premium Coffee Beans", "price": 150000, "quantity": 1 }
  ]
}
```

Example success response:

```json
{
  "orderId": "ORDER-ABC123DEF456",
  "grossAmount": 150000,
  "token": "snap-token",
  "redirectUrl": "https://app.sandbox.midtrans.com/snap/v2/vtweb/snap-token"
}
```

The frontend loads the Snap JS SDK dynamically using `/api/config`, then calls `snap.pay(token)` to show the popup. If Snap cannot load, it falls back to redirecting to `redirectUrl`.

## Development Tips

- To run via Gunicorn (production-style):  
  `gunicorn --bind 0.0.0.0:5000 app:app`
- `static/index.html` contains all frontend styles and logic. Feel free to replace it with your own UI or framework, just keep the API contract intact.
- The product catalogue lives in `app.py` (`PRODUCTS` constant). Adjust pricing or add items there.

## Testing Payments

1. Use your Midtrans *sandbox* server & client keys.
2. At checkout, Snap will pop up with Midtrans' demo payment options.
3. Use the test card numbers provided in the Midtrans dashboard to simulate success, pending, or failure flows.
4. Check your Midtrans dashboard to verify transactions were created.

## Troubleshooting

- **500 | configuration error** – Ensure both `MIDTRANS_SERVER_KEY` and `MIDTRANS_CLIENT_KEY` are exported in your shell/session.
- **Checkout fails with API error** – Inspect the returned `details` field; typically indicates invalid order amount or credentials.
- **Snap popup blocked** – Browsers may block popups if triggered outside the submit handler. The demo calls `snap.pay` directly inside the submit listener to keep it user-initiated.

