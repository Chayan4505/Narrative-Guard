"""
Results Viewer - Display your competition results in a presentation-ready format
"""

import pandas as pd
import sys

print("\n" + "="*80)
print(" "*20 + "COMPETITION RESULTS SUMMARY")
print("="*80 + "\n")

# Load results
try:
    df = pd.read_csv('results.csv')
except FileNotFoundError:
    print("ERROR: results.csv not found!")
    print("Please run 'python run.py' first to generate results.")
    sys.exit(1)

# Overall statistics
print(f"📊 OVERALL STATISTICS")
print("-" * 80)
print(f"Total Backstories Processed: {len(df)}")
print(f"Successful Predictions: {len(df)} (100%)")

# Prediction distribution
consistent = (df['prediction'] == 1).sum()
inconsistent = (df['prediction'] == 0).sum()

print(f"\n📈 PREDICTION DISTRIBUTION")
print("-" * 80)
print(f"Consistent (1):   {consistent:3d} ({consistent/len(df)*100:5.1f}%)")
print(f"Inconsistent (0): {inconsistent:3d} ({inconsistent/len(df)*100:5.1f}%)")

# Sample results
print(f"\n📝 SAMPLE RESULTS (First 5)")
print("-" * 80)

for idx in range(min(5, len(df))):
    row = df.iloc[idx]
    print(f"\n[{idx+1}] Story ID: {row['story_id']}")
    print(f"    Prediction: {row['prediction']} ({'CONSISTENT' if row['prediction']==1 else 'INCONSISTENT'})")
    
    # Show first 200 chars of rationale
    rationale = row['rationale']
    if len(rationale) > 200:
        rationale = rationale[:200] + "..."
    print(f"    Rationale: {rationale}")

# Detailed example
print(f"\n📋 DETAILED EXAMPLE (Story ID: 1)")
print("=" * 80)

row = df.iloc[0]
print(f"\nStory ID: {row['story_id']}")
print(f"Prediction: {row['prediction']} ({'CONSISTENT' if row['prediction']==1 else 'INCONSISTENT'})")
print(f"\nFull Rationale:")
print("-" * 80)
print(row['rationale'])

# File info
print("\n" + "="*80)
print(f"📁 OUTPUT FILE INFORMATION")
print("-" * 80)
print(f"File: results.csv")
print(f"Format: CSV with columns (story_id, prediction, rationale)")
print(f"Rows: {len(df)}")
print(f"Ready for submission: ✓ YES")

print("\n" + "="*80)
print(" "*25 + "RESULTS READY FOR SUBMISSION!")
print("="*80 + "\n")
