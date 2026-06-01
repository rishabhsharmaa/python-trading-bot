#!/usr/bin/env python3
import os
import sys
import argparse
from typing import List
from dotenv import load_dotenv

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.box import ROUNDED

# Adjust path to allow absolute package imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trading_bot.bot.logging_config import setup_logging
from trading_bot.bot.orders import OrderManager

console = Console()

def print_banner(mode_str: str):
    """Prints the startup banner to the console."""
    banner_text = Text()
    banner_text.append("Binance Futures Trading Bot\n", style="bold cyan")
    banner_text.append("USDT-M Testnet Order Placement", style="italic white")
    
    mode_color = "green" if mode_str == "LIVE" else "yellow"
    mode_tag = f"[{mode_color}]● {mode_str} MODE[/{mode_color}]"
    
    console.print(
        Panel(
            banner_text,
            box=ROUNDED,
            border_style="cyan",
            title=mode_tag,
            title_align="right",
            subtitle="v1.0.0",
            subtitle_align="left",
        )
    )

def print_request_table(args: argparse.Namespace, mode_str: str):
    """Prints a table showing the order parameters."""
    table = Table(title="[cyan]Order Request Summary[/cyan]", box=ROUNDED, border_style="dim white")
    table.add_column("Parameter", style="bold magenta", justify="left")
    table.add_column("Value", style="bold white", justify="right")
    
    table.add_row("Execution Mode", f"[bold green]{mode_str}[/]" if mode_str == "LIVE" else f"[bold yellow]{mode_str} (Simulated)[/]")
    table.add_row("Trading Symbol", str(args.symbol).upper())
    table.add_row("Order Side", f"[green]BUY[/]" if args.side.upper() == "BUY" else f"[red]SELL[/]")
    table.add_row("Order Type", args.type.upper())
    table.add_row("Order Quantity", f"{float(args.quantity):.4f}")
    
    if args.type.upper() == "LIMIT":
        table.add_row("Limit Price", f"${float(args.price):,.2f}")
    elif args.type.upper() == "STOP_MARKET":
        table.add_row("Stop Price", f"${float(args.stop_price):,.2f}")
        
    console.print(table)
    console.print()

def print_result_panel(success: bool, data: dict, error_message: str = None):
    """Displays the order result — either success details or the error."""
    if success and data:
        # Success Layout
        res_text = Text()
        res_text.append("✔ ORDER SUCCESSFULLY PLACED\n\n", style="bold green")
        
        # Build Table inside Panel
        table = Table(box=None, show_header=False, pad_edge=False)
        table.add_column("Key", style="bold dim white")
        table.add_column("Val", style="bold green")
        
        table.add_row("Order ID:", str(data.get("orderId")))
        table.add_row("Status:", str(data.get("status")))
        table.add_row("Executed Qty:", f"{float(data.get('executedQty', 0)):.4f}")
        table.add_row("Avg Price:", f"${float(data.get('avgPrice', 0)):,.2f}")
        
        if data.get("cumQuote") and float(data.get("cumQuote")) > 0:
            table.add_row("Cumulative Cost:", f"${float(data.get('cumQuote')):,.2f} USDT")
            
        table.add_row("Client Order ID:", str(data.get("clientOrderId")))
        
        console.print(
            Panel(
                table,
                title="[green]Execution Success[/green]",
                border_style="green",
                box=ROUNDED,
                expand=False
            )
        )
    else:
        # Failure Layout
        err_text = Text()
        err_text.append("✘ ORDER EXECUTION FAILED\n\n", style="bold red")
        err_text.append(error_message or "An unknown error occurred during execution.", style="white")
        
        console.print(
            Panel(
                err_text,
                title="[red]Execution Failure[/red]",
                border_style="red",
                box=ROUNDED,
                expand=False
            )
        )

def main():
    # Load Environment variables
    load_dotenv()
    
    # Configure argument parsing
    parser = argparse.ArgumentParser(
        description="CLI tool for placing orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "--symbol",
        type=str,
        required=True,
        help="Futures Symbol, e.g. BTCUSDT, ETHUSDT"
    )
    parser.add_argument(
        "--side",
        type=str,
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order Side (BUY/SELL)"
    )
    parser.add_argument(
        "--type",
        type=str,
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        help="Order Type (MARKET/LIMIT/STOP_MARKET)"
    )
    parser.add_argument(
        "--quantity",
        type=float,
        required=True,
        help="Order Quantity (contracts / base currency)"
    )
    parser.add_argument(
        "--price",
        type=float,
        help="Price (required for LIMIT orders)"
    )
    parser.add_argument(
        "--stop-price",
        type=float,
        help="Stop Price (required for STOP_MARKET orders)"
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Enforce Live Testnet Mode (fails if keys are missing)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output (prints DEBUG logs to terminal)"
    )
    
    args = parser.parse_args()
    
    # 1. Initialize Logging
    logger = setup_logging(verbose=args.verbose)
    
    # 2. Determine execution mode & check keys
    api_key = os.environ.get("BINANCE_API_KEY")
    api_secret = os.environ.get("BINANCE_API_SECRET")
    
    has_keys = bool(api_key and api_secret)
    
    if args.live:
        if not has_keys:
            console.print("[bold red]CRITICAL ERROR: --live flag specified, but BINANCE_API_KEY or BINANCE_API_SECRET is not configured in environment or .env file.[/]")
            sys.exit(1)
        mode_str = "LIVE"
        mock_mode = False
    else:
        if has_keys:
            mode_str = "LIVE"
            mock_mode = False
        else:
            mode_str = "MOCK"
            mock_mode = True
            
    # 3. Print Startup Screen
    print_banner(mode_str)
    
    # 4. Perform Arg Validation (CLI CLI validation before deeper logic)
    if args.type.upper() == "LIMIT" and args.price is None:
        console.print("[bold red]Error: Price (--price) must be specified for LIMIT orders.[/]")
        sys.exit(1)
        
    if args.type.upper() == "STOP_MARKET" and args.stop_price is None:
        console.print("[bold red]Error: Stop Price (--stop-price) must be specified for STOP_MARKET orders.[/]")
        sys.exit(1)
        
    # 5. Print Order Table
    print_request_table(args, mode_str)
    
    # 6. Initialize OrderManager & Execute Order
    try:
        # Create a spinner while executing order
        spinner_msg = "Contacting Binance Futures Testnet API..." if not mock_mode else "Simulating exchange trade execution..."
        with console.status(f"[bold cyan]{spinner_msg}[/]", spinner="dots"):
            manager = OrderManager(api_key=api_key, api_secret=api_secret, mock=mock_mode)
            report = manager.execute_order(
                symbol=args.symbol,
                side=args.side,
                order_type=args.type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price
            )
            
        # 7. Print Execution Report
        print_result_panel(
            success=report["success"],
            data=report["response_details"],
            error_message=report["error_message"]
        )
        
        if not report["success"]:
            sys.exit(1)
            
    except Exception as e:
        console.print(f"[bold red]An unhandled error occurred:[/] {e}")
        logger.exception("CLI unhandled exception:")
        sys.exit(1)

if __name__ == "__main__":
    main()
