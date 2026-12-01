"""
alerts.py — Generates extreme weather alerts from hybrid_forecast.csv.

Reads:  outputs/hybrid_forecast.csv
Writes: outputs/extreme_alerts.csv

Usage: python ai/alerts.py
"""

import pandas as pd

# ---------------------------------------------------------------------------
# Threshold configuration
# ---------------------------------------------------------------------------

# Prototype thresholds calibrated for operational hackathon demonstration.
THRESHOLDS = {
    'Heavy Rain':       {'column': 'rainfall',    'moderate': 4,  'high': 8},
    'High Temperature': {'column': 'temperature',  'moderate': 35, 'high': 37},
    'High Wind':        {'column': 'wind_speed',   'moderate': 25, 'high': 32},
}

# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------
INPUT_PATH  = 'outputs/hybrid_forecast.csv'
OUTPUT_PATH = 'outputs/extreme_alerts.csv'


def generate_alerts(input_path: str = INPUT_PATH, output_path: str = OUTPUT_PATH) -> pd.DataFrame:
    """
    Generates extreme weather alerts from hybrid_forecast.csv and writes extreme_alerts.csv.
    """
    df = pd.read_csv(input_path, parse_dates=['datetime'])

    chunks = []

    for event, cfg in THRESHOLDS.items():
        col      = cfg['column']
        moderate = cfg['moderate']
        high     = cfg['high']

        # Keep only rows that exceed the moderate threshold
        flagged = df[df[col].round(2) > moderate].copy()

        if flagged.empty:
            continue

        flagged['severity']       = flagged[col].apply(
            lambda v: 'High' if v > high else 'Moderate'
        )
        flagged['event']          = event
        flagged['forecast_value'] = flagged[col].round(2)
        flagged['threshold']      = moderate

        chunks.append(flagged[['city', 'datetime', 'event', 'severity',
                                'forecast_value', 'threshold']])

    if chunks:
        alerts = pd.concat(chunks, ignore_index=True)
    else:
        alerts = pd.DataFrame(columns=['city', 'datetime', 'event', 'severity',
                                       'forecast_value', 'threshold'])

    alerts.sort_values(['datetime', 'city', 'event'], inplace=True)
    alerts.reset_index(drop=True, inplace=True)

    if not alerts.empty:
        if alerts.isna().any().any():
            raise ValueError("Assertion failed: output contains NaN values — "
                             f"columns with NaN: {alerts.columns[alerts.isna().any()].tolist()}")

        bad_severity = set(alerts['severity'].unique()) - {'Moderate', 'High'}
        if bad_severity:
            raise ValueError(f"Assertion failed: unexpected severity values found: {bad_severity}")

        violated = alerts[alerts['forecast_value'] <= alerts['threshold']]
        if not violated.empty:
            raise ValueError(
                f"Assertion failed: {len(violated)} row(s) have forecast_value <= threshold:\n"
                f"{violated.head(5).to_string(index=False)}"
            )

    alerts.to_csv(output_path, index=False)

    print(f"Total Alerts: {len(alerts)}\n")
    print("--- Counts per Event ---")
    print(alerts['event'].value_counts() if not alerts.empty else "No alerts generated.")
    print("\n--- Counts per Severity ---")
    print(alerts['severity'].value_counts() if not alerts.empty else "No alerts generated.")
    print("\n--- Top 10 Cities by Alert Count ---")
    print(alerts['city'].value_counts().head(10) if not alerts.empty else "No alerts generated.")
    print("\n--- First 10 Rows ---")
    print(alerts.head(10).to_string(index=False))
    return alerts


if __name__ == '__main__':
    generate_alerts()
