import pandas as pd

# File paths
stats_csv = "tests/test_data/demo_data_stats/by_customer/supplier-os-hub.csv"
mapping_csv = (
    "tests/test_data/demo_data_grouped_by_app/supplier-os-hub-custid-to-name.csv"
)
output_csv = "tests/test_data/demo_data_stats/by_customer/supplier-os-hub_wide.csv"

# Load the stats CSV
stats_df = pd.read_csv(stats_csv)

# Load the mapping CSV
mapping_df = pd.read_csv(mapping_csv)


# Create a mapping from CustomerName (prefix) to CustomerID
def get_customer_id(name):
    for _, row in mapping_df.iterrows():
        if name.startswith(row["CustomerName"]):
            return row["CustomerID"]
    return None


stats_df["CustomerID"] = stats_df["CustomerName"].apply(get_customer_id)

# Drop rows where CustomerID could not be found
stats_df = stats_df.dropna(subset=["CustomerID"])

# Pivot: index=CustomerID, columns=Action_Metric, values=mean
stats_df["Action_Metric"] = stats_df["Action"] + "_" + stats_df["Metric"]
wide_df = stats_df.pivot_table(
    index="CustomerID", columns="Action_Metric", values="mean", aggfunc="first"
)

# Flatten columns
wide_df = wide_df.reset_index()

# Save to CSV
wide_df.to_csv(output_csv, index=False)

print(f"Wide-format CSV created: {output_csv}")
