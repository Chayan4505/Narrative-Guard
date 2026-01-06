"""
Fix the backstories CSV file to ensure all rows are properly formatted.
This script reads the original CSV and writes a properly formatted version.
"""

import csv
import sys

print("Fixing backstories.csv...")

# Read the original file
input_file = 'data/backstories/backstories.csv'
output_file = 'data/backstories/backstories_fixed.csv'

try:
    # Read all lines from the original file
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    print(f"Read {len(lines)} lines from original file")
    
    # Parse the data manually
    rows = []
    header = None
    current_row = []
    in_quotes = False
    
    for line_num, line in enumerate(lines, 1):
        # First line is header
        if line_num == 1:
            header = line.strip().split(',')
            continue
        
        # For data lines, we need to handle quotes carefully
        # Expected format: id,book_name,char,caption,content
        # The content field may contain commas and quotes
        
        parts = line.strip().split(',', 4)  # Split into max 5 parts
        if len(parts) >= 5:
            row_id, book_name, char, caption, content = parts
            rows.append([row_id, book_name, char, caption, content])
        elif len(parts) == 4:
            # Caption might be empty
            row_id, book_name, char, content = parts
            rows.append([row_id, book_name, char, '', content])
        else:
            print(f"Warning: Skipping malformed line {line_num}: {line[:50]}...")
    
    print(f"Parsed {len(rows)} data rows")
    
    # Write the fixed CSV
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        writer.writerows(rows)
    
    print(f"✓ Wrote {len(rows)} rows to {output_file}")
    
    # Verify the fixed file
    import pandas as pd
    df = pd.read_csv(output_file)
    print(f"✓ Verification: pandas can read {len(df)} rows")
    
    # Backup original and replace
    import shutil
    shutil.copy(input_file, 'data/backstories/backstories_original_backup.csv')
    shutil.copy(output_file, input_file)
    
    print(f"✓ Backed up original to backstories_original_backup.csv")
    print(f"✓ Replaced original file with fixed version")
    print(f"\n✓ SUCCESS: CSV file fixed! Now has {len(df)} backstories")
    
except Exception as e:
    print(f"✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
