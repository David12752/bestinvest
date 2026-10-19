from __future__ import annotations

from io import BytesIO

import pandas as pd

from src.models.analysis import AnalysisResult


def parse_ticker_text(raw_text: str) -> list[str]:
    normalized = raw_text.replace('\n', ',').replace('\t', ',').replace(';', ',')
    parts = [part.strip().upper() for part in normalized.split(',')]
    deduped: list[str] = []
    for part in parts:
        if part and part not in deduped:
            deduped.append(part)
    return deduped


def parse_tickers_from_dataframe(frame: pd.DataFrame) -> list[str]:
    if frame.empty:
        return []

    columns = {str(column).strip().lower(): column for column in frame.columns}
    preferred = columns.get('ticker') or columns.get('symbol')
    source_column = preferred if preferred is not None else frame.columns[0]
    series = frame[source_column].dropna().astype(str)
    return parse_ticker_text(','.join(series.tolist()))


def build_screener_dataframe(results: list[AnalysisResult]) -> pd.DataFrame:
    rows: list[dict] = []
    for result in results:
        mos_percent = None
        gap_percent = None
        if result.fair_value and result.current_price:
            mos_percent = round((1 - (result.current_price / result.fair_value)) * 100, 2)
        if result.margin_of_safety_price and result.current_price:
            gap_percent = round(((result.margin_of_safety_price / result.current_price) - 1) * 100, 2)
        rows.append(
            {
                'Ticker': result.ticker,
                'Company': result.company_name,
                'Business Quality': f"{result.business_quality.label} ({result.business_quality.score:.0f})",
                'Business Quality Score': result.business_quality.score,
                'Valuation': f"{result.valuation.label} ({result.valuation.score:.0f})",
                'Valuation Score': result.valuation.score,
                'Verdict': result.overall_verdict,
                'Current Price': result.current_price,
                'MOS Price': result.margin_of_safety_price,
                'Fair Value': result.fair_value,
                'MOS %': mos_percent,
                'Gap %': gap_percent,
                'Data Source': result.data_source,
                'NCAV Opportunity': result.ncav_opportunity_flag,
                'PE': result.pe_ratio,
                'PB': result.pb_ratio,
            }
        )
    if not rows:
        return pd.DataFrame(
            columns=[
                'Ticker', 'Company', 'Business Quality', 'Business Quality Score', 'Valuation', 'Valuation Score',
                'Verdict', 'Current Price', 'MOS Price', 'Fair Value', 'MOS %', 'Gap %', 'Data Source',
                'NCAV Opportunity', 'PE', 'PB',
            ]
        )
    return pd.DataFrame(rows)


def screener_csv_bytes(frame: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    frame.to_csv(buffer, index=False)
    return buffer.getvalue()
