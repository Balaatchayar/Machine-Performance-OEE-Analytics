
import pandas as pd
import numpy as np

# Input and output paths (same folder)
INPUT_CSV = "machine_data.csv"
OUTPUT_CSV = "oee_results.csv"

def compute_oee(input_csv=INPUT_CSV, output_csv=OUTPUT_CSV):
    df = pd.read_csv(input_csv)

    # Basic sanity checks
    required = ["timestamp","machine","planned_time_min","run_time_min","total_count","defect_count","ideal_cycle_time_sec"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in CSV: {missing}")

    # Convert types
    df["planned_time_min"] = pd.to_numeric(df["planned_time_min"], errors="coerce")
    df["run_time_min"] = pd.to_numeric(df["run_time_min"], errors="coerce")
    df["total_count"] = pd.to_numeric(df["total_count"], errors="coerce")
    df["defect_count"] = pd.to_numeric(df["defect_count"], errors="coerce")
    df["ideal_cycle_time_sec"] = pd.to_numeric(df["ideal_cycle_time_sec"], errors="coerce")

    # OEE components
    # Availability = run_time / planned_time
    df["availability"] = np.where(df["planned_time_min"]>0, df["run_time_min"] / df["planned_time_min"], 0.0)

    # Performance = (Ideal Cycle Time * Total Count) / Run Time
    # Make sure units line up: ideal_cycle_time in minutes per part
    df["ideal_ct_min"] = df["ideal_cycle_time_sec"] / 60.0
    df["performance_raw"] = np.where(df["run_time_min"]>0, (df["ideal_ct_min"] * df["total_count"]) / df["run_time_min"], 0.0)
    # Performance should not exceed 1.0 in theory; clip just in case
    df["performance"] = df["performance_raw"].clip(upper=1.0)

    # Quality = Good Count / Total Count
    df["good_count"] = (df["total_count"] - df["defect_count"]).clip(lower=0)
    df["quality"] = np.where(df["total_count"]>0, df["good_count"] / df["total_count"], 0.0)

    # OEE = A * P * Q
    df["oee"] = df["availability"] * df["performance"] * df["quality"]

    # Save
    out_cols = [
        "timestamp","machine","planned_time_min","run_time_min","total_count","defect_count","ideal_cycle_time_sec",
        "availability","performance","quality","oee"
    ]
    df[out_cols].to_csv(output_csv, index=False)
    print(f"Wrote: {output_csv}")

if __name__ == "__main__":
    compute_oee()
