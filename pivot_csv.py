import pandas as pd
import itertools

# Load the original CSV
df = pd.read_csv("zz-dump/field-service-os.csv")

# List of value columns (all except CustomerName, Date, Action)
value_cols = [
    col for col in df.columns if col not in ["CustomerName", "Date", "Action"]
]

# Pivot the table: each action becomes a set of columns
df_wide = df.pivot_table(
    index=["CustomerName", "Date"],
    columns="Action",
    values=value_cols,
    aggfunc="first",  # or 'sum' if you expect duplicates and want to aggregate
)

# Flatten the MultiIndex columns
df_wide.columns = [f"{action}_{val}" for val, action in df_wide.columns]
df_wide = df_wide.reset_index()

# Ensure all possible action/value columns are present
actions = df["Action"].unique()
all_columns = [
    f"{action}_{val}" for action, val in itertools.product(actions, value_cols)
]

for col in all_columns:
    if col not in df_wide.columns:
        df_wide[col] = pd.NA  # or np.nan

# Reorder columns: CustomerName, Date, then all action/value columns
df_wide = df_wide[["CustomerName", "Date"] + all_columns]

# Save to a new CSV
df_wide.to_csv(
    "tests/test_data/demo_data_grouped_by_app/field-service-os.csv", index=False
)

print(
    "Wide-format CSV created: tests/test_data/demo_data_grouped_by_app/field-service-os.csv"
)
