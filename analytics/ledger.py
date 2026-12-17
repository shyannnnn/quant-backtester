"""Round-trip trade ledger and realised vs unrealised P&L."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class LedgerReport:
    """Completed trades, any open position, and summary statistics."""

    trades: pd.DataFrame
    open_position: dict | None
    stats: dict


def _recorded_fills(daily: pd.DataFrame) -> pd.DataFrame:
    fills = daily.attrs.get("fills")
    if not isinstance(fills, pd.DataFrame):
        raise ValueError(
            "Trade ledger requires recorded fill metadata in data.attrs['fills']."
        )
    required = {"date", "action", "shares", "fill_price", "commission", "slippage"}
    missing = required.difference(fills.columns)
    if not fills.empty and missing:
        raise ValueError(f"Recorded fills are missing required fields: {sorted(missing)}.")
    return fills.reset_index(drop=True)


def _holding_trading_days(index: pd.Index, entry, exit_) -> int:
    loc = index.get_indexer([entry, exit_])
    if loc[0] < 0 or loc[1] < 0:
        return 0
    return int(loc[1] - loc[0])


def build_ledger(daily: pd.DataFrame) -> LedgerReport:
    """Build completed round trips from the engine's recorded fill metadata.

    Gross P&L uses fill prices (slippage is already in the fill).
    Slippage is also stored as the dollar gap vs the unadjusted open/close
    so it can be inspected without subtracting it twice from net P&L.
    Net P&L = gross P&L - commission - borrow.

    The engine's fill records are required; daily position columns alone
    cannot reconstruct both legs of a reversal at their individual prices.
    An open position at the end of the sample is marked at the last close
    and reported as unrealised. Exit costs are not assumed until a fill.
    """
    fills = _recorded_fills(daily)

    completed = []
    open_fill = None
    borrow_by_date = daily["Borrow_Cost"] if "Borrow_Cost" in daily.columns else None

    def borrow_between(start, end) -> float:
        if borrow_by_date is None:
            return 0.0
        return float(borrow_by_date.loc[start:end].sum())

    for fill in fills.to_dict("records"):
        action = fill["action"]
        if action in ("open_long", "open_short"):
            if open_fill is not None:
                raise ValueError("Recorded fills open a position before closing the prior one.")
            open_fill = fill
            continue
        if action not in ("close_long", "close_short"):
            raise ValueError(f"Unsupported recorded fill action: {action!r}.")
        if open_fill is None:
            raise ValueError(f"Recorded fill {action!r} has no matching open position.")

        side = "long" if open_fill["action"] == "open_long" else "short"
        expected_close = "close_long" if side == "long" else "close_short"
        if action != expected_close:
            raise ValueError(
                f"Recorded {side} position must close with {expected_close!r}, not {action!r}."
            )
        shares = float(open_fill["shares"])
        entry_px = float(open_fill["fill_price"])
        exit_px = float(fill["fill_price"])
        if side == "long":
            gross = (exit_px - entry_px) * shares
        else:
            gross = (entry_px - exit_px) * shares
        commission = float(open_fill["commission"]) + float(fill["commission"])
        slippage = float(open_fill["slippage"]) + float(fill["slippage"])
        borrow = borrow_between(open_fill["date"], fill["date"])
        net = gross - commission - borrow
        entry_notional = shares * entry_px
        pct = net / entry_notional if entry_notional else float("nan")
        entry_date = pd.Timestamp(open_fill["date"])
        exit_date = pd.Timestamp(fill["date"])
        completed.append(
            {
                "side": side,
                "entry_date": entry_date,
                "entry_price": entry_px,
                "exit_date": exit_date,
                "exit_price": exit_px,
                "shares": shares,
                "position_size": entry_notional,
                "gross_pnl": gross,
                "commission": commission,
                "slippage": slippage,
                "borrow": borrow,
                "net_pnl": net,
                "pct_return": pct,
                "holding_trading_days": _holding_trading_days(daily.index, entry_date, exit_date),
                "holding_calendar_days": int((exit_date - entry_date).days),
            }
        )
        open_fill = None

    trades = pd.DataFrame(completed)
    open_position = None
    unrealised = 0.0
    if open_fill is not None:
        side = "long" if open_fill["action"] == "open_long" else "short"
        shares = float(open_fill["shares"])
        entry_px = float(open_fill["fill_price"])
        mark = float(daily["Close"].iloc[-1])
        mark_date = daily.index[-1]
        if side == "long":
            unrealised_gross = (mark - entry_px) * shares
        else:
            unrealised_gross = (entry_px - mark) * shares
        borrow = borrow_between(open_fill["date"], mark_date)
        entry_commission = float(open_fill["commission"])
        unrealised = unrealised_gross - entry_commission - borrow
        open_position = {
            "side": side,
            "entry_date": pd.Timestamp(open_fill["date"]),
            "entry_price": entry_px,
            "mark_date": mark_date,
            "mark_price": mark,
            "shares": shares,
            "position_size": shares * entry_px,
            "gross_unrealised": unrealised_gross,
            "commission_paid": float(open_fill["commission"]),
            "slippage_paid": float(open_fill["slippage"]),
            "borrow": borrow,
            "net_unrealised": unrealised,
        }

    realised = float(trades["net_pnl"].sum()) if not trades.empty else 0.0
    if trades.empty:
        win_rate = float("nan")
        avg_win = float("nan")
        avg_loss = float("nan")
        profit_factor = float("nan")
        n_wins = 0
        n_losses = 0
    else:
        wins = trades.loc[trades["net_pnl"] > 0, "net_pnl"]
        losses = trades.loc[trades["net_pnl"] < 0, "net_pnl"]
        n_wins = int(len(wins))
        n_losses = int(len(losses))
        win_rate = n_wins / len(trades)
        avg_win = float(wins.mean()) if n_wins else float("nan")
        avg_loss = float(losses.mean()) if n_losses else float("nan")
        win_sum = float(wins.sum()) if n_wins else 0.0
        loss_sum = float(losses.abs().sum()) if n_losses else 0.0
        if loss_sum == 0 and win_sum > 0:
            profit_factor = float("inf")
        elif loss_sum == 0:
            profit_factor = float("nan")
        else:
            profit_factor = win_sum / loss_sum

    stats = {
        "n_trades": int(len(trades)),
        "n_wins": n_wins,
        "n_losses": n_losses,
        "win_rate": win_rate,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "realised_pnl": realised,
        "unrealised_pnl": unrealised,
        "total_pnl": realised + unrealised,
    }
    return LedgerReport(trades=trades, open_position=open_position, stats=stats)


def print_ledger(report: LedgerReport, title: str | None = None) -> None:
    """Print completed trades, any open position, and ledger stats."""
    if title:
        print(title)
    if report.trades.empty:
        print("Completed trades: none")
    else:
        shown = report.trades.copy()
        shown["entry_date"] = shown["entry_date"].dt.strftime("%Y-%m-%d")
        shown["exit_date"] = shown["exit_date"].dt.strftime("%Y-%m-%d")
        print("Completed trades (realised):")
        print(shown.to_string(index=False, float_format=lambda x: f"{x:,.4f}"))

    if report.open_position is None:
        print("Open position: none (no unrealised P&L)")
    else:
        pos = report.open_position
        print("Open position (unrealised, marked at last close):")
        print(
            f"  {pos['side']} {pos['shares']:.4f} shares from "
            f"{pd.Timestamp(pos['entry_date']).date()} @ {pos['entry_price']:.4f} "
            f"marked {pd.Timestamp(pos['mark_date']).date()} @ {pos['mark_price']:.4f}"
        )
        print(
            f"  Gross unrealised: ${pos['gross_unrealised']:.2f} | "
            f"Entry commission: ${pos['commission_paid']:.2f} | "
            f"Borrow so far: ${pos['borrow']:.2f} | "
            f"Net unrealised: ${pos['net_unrealised']:.2f}"
        )
        print("  Exit commission/slippage are not included until a fill.")

    s = report.stats
    wr = s["win_rate"]
    wr_text = "n/a" if pd.isna(wr) else f"{wr * 100:.2f}%"
    pf = s["profit_factor"]
    if pd.isna(pf):
        pf_text = "n/a"
    elif pf == float("inf"):
        pf_text = "inf"
    else:
        pf_text = f"{pf:.2f}"
    avg_win = "n/a" if pd.isna(s["avg_win"]) else f"${s['avg_win']:.2f}"
    avg_loss = "n/a" if pd.isna(s["avg_loss"]) else f"${s['avg_loss']:.2f}"
    print(
        f"Win rate: {wr_text} ({s['n_wins']} wins / {s['n_losses']} losses / "
        f"{s['n_trades']} realised trades)"
    )
    print(f"Average winning trade: {avg_win}")
    print(f"Average losing trade: {avg_loss}")
    print(f"Profit factor: {pf_text}")
    print(f"Total realised P&L: ${s['realised_pnl']:.2f}")
    print(f"Unrealised P&L: ${s['unrealised_pnl']:.2f}")
    print(f"Realised + unrealised: ${s['total_pnl']:.2f}")
