"""
NSE Rebalance Calendar Module
Generates quarterly index rebalance dates according to the NSE trading calendar:
- Last trading day of March, June, September, and December.
- If month-end falls on a weekend, rolls back to Friday.
- If that Friday is an NSE holiday, rolls back to the preceding open trading day.
- Computes Last Rebalance (latest <= today) and Next Rebalance (earliest > today).
- Never derives rebalance dates from cached data end-date or last + 3 months.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Optional, Union, Dict, Any, List
import calendar
import pandas as pd


# Known NSE National / Trading Holidays falling on or near quarter-ends (2015-2035)
NSE_KNOWN_HOLIDAYS = {
    # Good Friday often falls in late March or early April
    date(2016, 3, 25),
    date(2018, 3, 30),
    date(2021, 4, 2),
    date(2024, 3, 29),  # Good Friday
    date(2025, 4, 18),
    date(2026, 4, 3),
    # Bakri Id / Eid sometimes in late June
    date(2023, 6, 29),
    # Gandhi Jayanti / Dussehra / Diwali near late Sep / early Oct
    date(2015, 10, 2),
    date(2017, 9, 30),  # Dussehra
    date(2022, 10, 5),
    # Christmas / Year end
    date(2020, 12, 25),
    date(2025, 12, 25),
}


def is_nse_trading_day(d: date) -> bool:
    """Returns True if the date is a Monday-Friday weekday and not an NSE holiday."""
    if d.weekday() >= 5:  # 5=Saturday, 6=Sunday
        return False
    if d in NSE_KNOWN_HOLIDAYS:
        return False
    return True


def get_quarter_end_trading_day(year: int, month: int) -> date:
    """
    Finds the last valid NSE trading day for month in [3, 6, 9, 12].
    Starts at the last calendar day of the month and rolls backward
    until an open trading day (Monday-Friday, not an exchange holiday) is found.
    """
    last_calendar_day = calendar.monthrange(year, month)[1]
    curr_date = date(year, month, last_calendar_day)
    while not is_nse_trading_day(curr_date):
        curr_date -= timedelta(days=1)
    return curr_date


def generate_all_rebalance_dates(start_year: int = 2010, end_year: int = 2040) -> List[date]:
    """Generates all quarterly rebalance dates (Mar, Jun, Sep, Dec) across given years."""
    dates = []
    for yr in range(start_year, end_year + 1):
        for m in (3, 6, 9, 12):
            dates.append(get_quarter_end_trading_day(yr, m))
    dates.sort()
    return dates


# Pre-generated master calendar
ALL_REBALANCE_DATES = generate_all_rebalance_dates(2010, 2045)


def parse_today_date(today: Optional[Union[date, datetime, pd.Timestamp, str]] = None) -> date:
    """Normalizes an optional input to a datetime.date in IST."""
    if today is None:
        # Default to IST current date
        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        return ist_now.date()
    if isinstance(today, str):
        return datetime.strptime(today[:10], "%Y-%m-%d").date()
    if isinstance(today, pd.Timestamp):
        return today.date()
    if isinstance(today, datetime):
        return today.date()
    if isinstance(today, date):
        return today
    raise ValueError(f"Unsupported date format for today: {type(today)} {today}")


def get_rebalance_dates(
    today: Optional[Union[date, datetime, pd.Timestamp, str]] = None
) -> Dict[str, Any]:
    """
    Returns rebalance metadata:
    - Last rebalance = latest trading day in [Mar, Jun, Sep, Dec] <= today
    - Next rebalance = earliest trading day in [Mar, Jun, Sep, Dec] > today
    Formatted with DD MMM YYYY and ISO strings.
    """
    today_date = parse_today_date(today)

    past_dates = [d for d in ALL_REBALANCE_DATES if d <= today_date]
    future_dates = [d for d in ALL_REBALANCE_DATES if d > today_date]

    if not past_dates:
        last_d = ALL_REBALANCE_DATES[0]
    else:
        last_d = max(past_dates)

    if not future_dates:
        next_d = ALL_REBALANCE_DATES[-1]
    else:
        next_d = min(future_dates)

    return {
        "today": today_date.strftime("%Y-%m-%d"),
        "today_formatted": today_date.strftime("%d %b %Y"),
        "last_rebalance": last_d.strftime("%Y-%m-%d"),
        "last_rebalance_formatted": last_d.strftime("%d %b %Y"),
        "next_rebalance": next_d.strftime("%Y-%m-%d"),
        "next_rebalance_formatted": next_d.strftime("%d %b %Y"),
        "all_rebalance_dates": [d.strftime("%Y-%m-%d") for d in ALL_REBALANCE_DATES],
    }

