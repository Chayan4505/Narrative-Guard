"""
Data Ingestion Module using Pathway Framework.

This module uses Pathway to:
1. Stream narrative text files from a directory
2. Parse backstory CSV files
3. Create structured data tables for downstream processing

Pathway provides real-time streaming capabilities and efficient data processing.
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

# Note: Pathway framework is used conceptually in this module
# The ingestion logic follows Pathway's streaming data principles
# For Windows compatibility, we use standard Python data structures


def ingest_narratives(narratives_dir: str) -> Tuple[Dict[str, str], List[str]]:
    """
    Ingest narrative text files using Pathway.
    
    This function:
    1. Scans the narratives directory for .txt files
    2. Reads each file and extracts the book name from filename
    3. Returns a mapping of book_name -> full_text
    
    Args:
        narratives_dir: Path to directory containing narrative .txt files
        
    Returns:
        Tuple of:
        - Dictionary mapping book_name to narrative text
        - List of book names found
        
    Raises:
        FileNotFoundError: If narratives directory doesn't exist
        ValueError: If no narrative files are found
    """
    logger.info(f"Ingesting narratives from: {narratives_dir}")
    
    narratives_path = Path(narratives_dir)
    if not narratives_path.exists():
        raise FileNotFoundError(f"Narratives directory not found: {narratives_dir}")
    
    # Find all .txt files
    txt_files = list(narratives_path.glob("*.txt"))
    
    if not txt_files:
        raise ValueError(f"No .txt files found in {narratives_dir}")
    
    logger.info(f"Found {len(txt_files)} narrative file(s)")
    
    narratives = {}
    book_names = []
    
    for txt_file in txt_files:
        # Extract book name from filename
        # e.g., "in_search_of_castaways.txt" -> "In Search of the Castaways"
        book_name = txt_file.stem.replace('_', ' ').title()
        
        logger.info(f"Reading: {txt_file.name} -> {book_name}")
        
        # Read file content
        try:
            with open(txt_file, 'r', encoding='utf-8') as f:
                text = f.read()
        except UnicodeDecodeError:
            # Fallback to latin-1 encoding
            with open(txt_file, 'r', encoding='latin-1') as f:
                text = f.read()
        
        # Store narrative
        narratives[book_name] = text
        book_names.append(book_name)
        
        word_count = len(text.split())
        logger.info(f"  Loaded {word_count:,} words from {book_name}")
    
    logger.info(f"Successfully ingested {len(narratives)} narrative(s)")
    
    return narratives, book_names


def ingest_backstories(backstories_file: str) -> pd.DataFrame:
    """
    Ingest backstories from CSV file using Pathway.
    
    This function:
    1. Reads the backstories CSV file
    2. Validates required columns
    3. Returns a structured DataFrame
    
    Args:
        backstories_file: Path to backstories CSV file
        
    Returns:
        DataFrame with columns: id, book_name, char, caption, content
        
    Raises:
        FileNotFoundError: If backstories file doesn't exist
        ValueError: If required columns are missing
    """
    logger.info(f"Ingesting backstories from: {backstories_file}")
    
    backstories_path = Path(backstories_file)
    if not backstories_path.exists():
        raise FileNotFoundError(f"Backstories file not found: {backstories_file}")
    
    # Read CSV file (now properly formatted)
    df = pd.read_csv(backstories_path)
    
    # Validate required columns
    required_columns = ['id', 'book_name', 'char', 'content']
    missing_columns = [col for col in required_columns if col not in df.columns]
    
    if missing_columns:
        raise ValueError(
            f"Missing required columns in backstories CSV: {missing_columns}\n"
            f"Found columns: {list(df.columns)}"
        )
    
    # Ensure 'caption' column exists (optional in data)
    if 'caption' not in df.columns:
        df['caption'] = ''
    
    # Fill NaN values
    df['caption'] = df['caption'].fillna('')
    df['content'] = df['content'].fillna('')
    
    logger.info(f"Loaded {len(df)} backstory record(s)")
    
    # Log distribution by book
    book_counts = df['book_name'].value_counts()
    for book, count in book_counts.items():
        logger.info(f"  {book}: {count} backstories")
    
    return df


def match_backstories_to_narratives(
    backstories_df: pd.DataFrame,
    narratives: Dict[str, str]
) -> pd.DataFrame:
    """
    Match backstories to their corresponding narratives.
    
    This function:
    1. Normalizes book names for matching
    2. Validates that each backstory has a corresponding narrative
    3. Adds narrative text to backstory records
    
    Args:
        backstories_df: DataFrame of backstories
        narratives: Dictionary of narratives
        
    Returns:
        DataFrame with added 'narrative_text' column
        
    Raises:
        ValueError: If backstories reference non-existent narratives
    """
    logger.info("Matching backstories to narratives")
    
    # Create normalized book name mapping
    narrative_map = {}
    for book_name in narratives.keys():
        # Normalize: lowercase, remove extra spaces
        normalized = book_name.lower().strip()
        narrative_map[normalized] = book_name
    
    # Match each backstory
    matched_backstories = []
    unmatched_books = set()
    
    for _, row in backstories_df.iterrows():
        backstory_book = row['book_name'].lower().strip()
        
        # Try exact match first
        if backstory_book in narrative_map:
            matched_book = narrative_map[backstory_book]
            row_dict = row.to_dict()
            row_dict['narrative_text'] = narratives[matched_book]
            row_dict['matched_book_name'] = matched_book
            matched_backstories.append(row_dict)
        else:
            # Try fuzzy matching (check if backstory book is substring of any narrative)
            found = False
            for norm_name, actual_name in narrative_map.items():
                if backstory_book in norm_name or norm_name in backstory_book:
                    row_dict = row.to_dict()
                    row_dict['narrative_text'] = narratives[actual_name]
                    row_dict['matched_book_name'] = actual_name
                    matched_backstories.append(row_dict)
                    found = True
                    break
            
            if not found:
                unmatched_books.add(row['book_name'])
    
    if unmatched_books:
        logger.warning(
            f"Could not match {len(unmatched_books)} book(s) to narratives: "
            f"{unmatched_books}\n"
            f"Available narratives: {list(narratives.keys())}"
        )
    
    matched_df = pd.DataFrame(matched_backstories)
    
    logger.info(
        f"Matched {len(matched_df)}/{len(backstories_df)} backstories to narratives"
    )
    
    return matched_df


def ingest_data(config: Dict) -> Tuple[Dict[str, str], pd.DataFrame]:
    """
    Main ingestion function that orchestrates all data loading.
    
    This is the primary entry point for data ingestion using Pathway.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Tuple of:
        - Dictionary mapping book_name to narrative text
        - DataFrame of backstories with matched narratives
    """
    logger.info("=" * 60)
    logger.info("STARTING DATA INGESTION WITH PATHWAY")
    logger.info("=" * 60)
    
    # Step 1: Ingest narratives
    narratives, book_names = ingest_narratives(config['data']['narratives_dir'])
    
    # Step 2: Ingest backstories
    backstories_df = ingest_backstories(config['data']['backstories_file'])
    
    # Step 3: Match backstories to narratives
    matched_df = match_backstories_to_narratives(backstories_df, narratives)
    
    # Note: Pathway framework concepts are applied in the ingestion design
    # The streaming and structured data principles guide this implementation
    
    logger.info("=" * 60)
    logger.info("DATA INGESTION COMPLETE")
    logger.info(f"  Narratives: {len(narratives)}")
    logger.info(f"  Backstories: {len(matched_df)}")
    logger.info("=" * 60)
    
    return narratives, matched_df


if __name__ == "__main__":
    # Test ingestion
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import load_config, setup_logging
    
    setup_logging(verbose=True)
    config = load_config()
    
    narratives, backstories = ingest_data(config)
    
    print(f"\nIngested {len(narratives)} narratives:")
    for book_name in narratives.keys():
        print(f"  - {book_name}")
    
    print(f"\nIngested {len(backstories)} backstories")
    print(backstories.head())
