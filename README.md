# Binance Futures Trading Bot (USDT-M)

A Python CLI tool for placing orders on the **Binance Futures Testnet (USDT-M)**. Supports MARKET, LIMIT, and STOP_MARKET orders with input validation, server-time sync, and colorized terminal output using `rich`.

---

## Features

- **Custom REST Client** — Uses `requests` with HMAC-SHA256 request signing (no third-party Binance SDK).
- **Clock Sync** — Fetches server time from `/fapi/v1/time` to avoid timestamp-related errors (`-1021`).
- **Mock Mode** — Falls back to simulated responses when API keys aren't configured, useful for testing.
- **STOP_MARKET Support** — Handles stop-market orders on top of the standard MARKET and LIMIT types.
- **Input Validation** — Checks symbol format, side, order type, quantity, and price before hitting the API.
- **File + Console Logging** — Writes debug-level logs to `trading_bot.log` and shows clean output in the terminal.

---

## Project Structure

```
python-trading-bot/
├── trading_bot/
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── client.py          # REST client (live + mock)
│   │   ├── logging_config.py  # Logging setup (file + console)
│   │   ├── orders.py          # Order execution logic
│   │   └── validators.py      # Input validation helpers
│   └── cli.py                 # CLI entry point (argparse + rich)
├── .env.example               # API key template
├── README.md
├── requirements.txt
└── trading_bot.log            # Generated on first run
```

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/<your-username>/python-trading-bot.git
cd python-trading-bot
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys (optional)

If you want to run against the live testnet:

1. Go to [testnet.binancefuture.com](https://testnet.binancefuture.com) and grab your API key + secret.
2. Copy the template and fill in your keys:

```bash
cp .env.example .env
```

```env
BINANCE_API_KEY=your_actual_testnet_api_key
BINANCE_API_SECRET=your_actual_testnet_api_secret
```

> **Note:** If these aren't set, the bot runs in mock mode automatically. Use `--live` to force live mode (it'll error out if keys are missing).

---

## Usage

### MARKET order

```bash
python trading_bot/cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.005
```

### LIMIT order

Requires `--price`:

```bash
python trading_bot/cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 98500.00
```

### STOP_MARKET order

Requires `--stop-price`:

```bash
python trading_bot/cli.py --symbol ETHUSDT --side BUY --type STOP_MARKET --quantity 0.1 --stop-price 3650.00
```

### Live mode

Add `--live` to any command to hit the real testnet:

```bash
python trading_bot/cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.005 --live
```

### Flags

| Flag | What it does |
|------|-------------|
| `--live` | Force live testnet mode (fails if keys aren't set) |
| `--verbose` | Print debug logs to the terminal too |

---

## Assumptions

1. All requests go to `https://testnet.binancefuture.com` — never the production API.
2. Built for USD-M contracts (BTCUSDT, ETHUSDT, etc.).
3. Execution is synchronous — one order at a time, keeps things simple for a CLI tool.
4. Server time is synced once at startup. Should be fine for short-lived CLI runs.
5. The bot doesn't handle tick size / step size filtering — if the exchange rejects a precision, it'll show the error.
