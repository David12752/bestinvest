from __future__ import annotations


def format_currency(value: float | None, currency: str = 'USD') -> str:
    if value is None:
        return 'N/A'
    symbol = '$' if currency == 'USD' else currency
    return f'{symbol}{value:,.2f}'


def format_percent(value: float | None) -> str:
    if value is None:
        return 'N/A'
    return f'{value:.2%}'
