import pandas as pd
from datetime import datetime

# File paths
stats_csv = "tests/test_data/demo_data_stats/by_time/supplier-os-hub.csv"
output_csv = "tests/test_data/demo_data_stats/by_time/supplier-os-hub_wide.csv"

# Load the stats CSV
stats_df = pd.read_csv(stats_csv)

# Convert TimeRange to date (DD-MM-YYYY) using the start timestamp


def timerange_to_date(timerange):
    start_ms = int(timerange.split("-")[0])
    dt = datetime.utcfromtimestamp(start_ms / 1000)
    return dt.strftime("%d-%m-%Y")


stats_df["Date"] = stats_df["TimeRange"].apply(timerange_to_date)

# Pivot: index=Date, columns=Action_Metric, values=mean
stats_df["Action_Metric"] = stats_df["Action"] + "_" + stats_df["Metric"]
wide_df = stats_df.pivot_table(
    index="Date", columns="Action_Metric", values="mean", aggfunc="first"
)

# Flatten columns
wide_df = wide_df.reset_index()

# Save to CSV
wide_df.to_csv(output_csv, index=False)

print(f"Wide-format CSV created: {output_csv}")
