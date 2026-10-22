import pandas as pd
import os

# Define your three files based on your sizes
csv_files = ["file_3000.csv", "file_450.csv", "file_250.csv"]
output_merged_csv = "final_combined_emails.csv"

dataframes = []
is_compatible = True

print("--- Starting Compatibility Check ---")

# 1. Load files and handle email quote parsing
for file in csv_files:
    if not os.path.exists(file):
        print(f"❌ Error: File '{file}' does not exist.")
        is_compatible = False
        continue
        
    try:
        # Load CSV using standard UTF-8 settings to safely interpret email text quotes
        df = pd.read_csv(file, encoding="utf-8-sig")
        dataframes.append((file, df))
        print(f"📋 Loaded '{file}': {df.shape[0]} rows, Columns: {list(df.columns)}")
    except Exception as e:
        print(f"❌ Error parsing '{file}': Mismatched quotes or broken text structure. Details: {e}")
        is_compatible = False

# 2. Cross-check column order compatibility
if is_compatible and len(dataframes) == len(csv_files):
    base_file, base_df = dataframes[0]
    base_columns = list(base_df.columns)
    
    for file, df in dataframes[1:]:
        current_columns = list(df.columns)
        if current_columns != base_columns:
            print(f"❌ Incompatibility Found!")
            print(f"   -> '{base_file}' columns: {base_columns}")
            print(f"   -> '{file}' columns: {current_columns}")
            is_compatible = False
            break

# 3. Final Merge Execution
if is_compatible:
    print("\n✅ Compatibility Check Passed! Merging files...")
    
    # Combine all DataFrames sequentially and reset the row index to 0-3699
    merged_df = pd.concat([df for _, df in dataframes], ignore_index=True)
    
    # Save the consolidated data cleanly
    merged_df.to_csv(output_merged_csv, index=False, encoding="utf-8-sig")
    
    print(f"\n🎉 Success! Combined file saved as '{output_merged_csv}'")
    print(f"   Expected Total Rows: 3700 | Actual Total Rows: {len(merged_df)}")
else:
    print("\n⛔ Merge aborted due to structural incompatibility.")
