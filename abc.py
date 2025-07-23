import pandas as pd
import numpy as np

# Read the CSV file
input_path = "tests/test_data/demo_data_grouped_by_app/field-service-os.csv"
output_path = "tests/test_data/demo_data_grouped_by_app/field-service-os_cleaned.csv"

df = pd.read_csv(input_path)

# Replace NaN (empty) values with 0.0
# First, replace empty strings with np.nan, then fillna
for col in df.columns:
    df[col] = df[col].replace("", np.nan)
df = df.fillna(0.0)

# Cast all columns except 'CustomerName' and 'Date' to float
to_cast = [col for col in df.columns if col not in ["CustomerName", "Date"]]
df[to_cast] = df[to_cast].astype(float)

# Save to new CSV
df.to_csv(output_path, index=False)
