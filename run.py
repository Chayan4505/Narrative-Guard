"""
Main Execution Script for Pathway Narrative Reasoning System.

This script orchestrates the complete pipeline:
1. Load configuration and environment
2. Ingest narratives and backstories (using Pathway)
3. Chunk narratives
4. Generate embeddings and build vector store
5. For each backstory:
   a. Extract claims
   b. Retrieve evidence
   c. Verify claims
   d. Classify as consistent/inconsistent
6. Save results to CSV

Usage:
    python run.py
"""

import sys
from pathlib import Path
import logging
import pandas as pd
from tqdm import tqdm

# Add src to path
sys.path.append(str(Path(__file__).parent))

from src.utils import (
    load_config,
    load_environment,
    setup_logging,
    validate_data_structure,
    ensure_directory
)
from src.ingest import ingest_data
from src.chunk import chunk_narratives
from src.embed import build_vector_store
from src.retrieve import create_retriever
from src.reason import create_reasoning_engine
from src.classify import Classifier, format_results_for_csv

logger = logging.getLogger(__name__)


def main():
    """Main execution function."""
    
    print("=" * 80)
    print("PATHWAY NARRATIVE REASONING SYSTEM")
    print("Track A - Kharagpur Data Science Hackathon 2026")
    print("=" * 80)
    print()
    
    # Step 0: Setup
    print("Step 0: Loading configuration and environment...")
    try:
        config = load_config()
        load_environment()
        setup_logging(verbose=config['system']['verbose'])
        validate_data_structure(config)
        
        logger.info("Configuration loaded successfully")
        logger.info(f"Random seed: {config['system']['random_seed']}")
        
    except Exception as e:
        print(f"ERROR: Failed to load configuration: {e}")
        print("\nPlease ensure:")
        print("  1. config.yaml exists and is valid")
        print("  2. .env file exists with OPENAI_API_KEY")
        print("  3. Data directories exist")
        return 1
    
    print("✓ Configuration loaded\n")
    
    # Step 1: Ingest Data
    print("Step 1: Ingesting data with Pathway...")
    try:
        narratives, backstories_df = ingest_data(config)
        print(f"✓ Ingested {len(narratives)} narratives")
        print(f"✓ Ingested {len(backstories_df)} backstories\n")
        
    except Exception as e:
        logger.error(f"Data ingestion failed: {e}", exc_info=True)
        print(f"ERROR: Data ingestion failed: {e}")
        return 1
    
    # Step 2: Chunk Narratives
    print("Step 2: Chunking narratives...")
    try:
        chunks_dict = chunk_narratives(narratives, config)
        total_chunks = sum(len(chunks) for chunks in chunks_dict.values())
        print(f"✓ Created {total_chunks} chunks\n")
        
    except Exception as e:
        logger.error(f"Chunking failed: {e}", exc_info=True)
        print(f"ERROR: Chunking failed: {e}")
        return 1
    
    # Step 3: Build Vector Store
    print("Step 3: Building vector store (generating embeddings)...")
    print("   This may take a few minutes on first run...")
    try:
        vector_store, embedding_generator = build_vector_store(chunks_dict, config)
        print(f"✓ Vector store built with {vector_store.index.ntotal} vectors\n")
        
    except Exception as e:
        logger.error(f"Vector store building failed: {e}", exc_info=True)
        print(f"ERROR: Vector store building failed: {e}")
        return 1
    
    # Step 4: Create Retriever
    print("Step 4: Initializing evidence retriever...")
    try:
        retriever = create_retriever(vector_store, embedding_generator, config)
        print(f"✓ Retriever initialized (top_k={config['retrieval']['top_k']})\n")
        
    except Exception as e:
        logger.error(f"Retriever creation failed: {e}", exc_info=True)
        print(f"ERROR: Retriever creation failed: {e}")
        return 1
    
    # Step 5: Create Reasoning Engine
    print("Step 5: Initializing reasoning engine...")
    try:
        reasoning_engine = create_reasoning_engine(retriever, config)
        print(f"✓ Reasoning engine initialized\n")
        
    except Exception as e:
        logger.error(f"Reasoning engine creation failed: {e}", exc_info=True)
        print(f"ERROR: Reasoning engine creation failed: {e}")
        return 1
    
    # Step 6: Create Classifier
    print("Step 6: Initializing classifier...")
    classifier = Classifier()
    print(f"✓ Classifier initialized\n")
    
    # Step 7: Process Backstories
    print("Step 7: Processing backstories...")
    print(f"   Total backstories to process: {len(backstories_df)}")
    print()
    
    reasoning_results = []
    
    # Use tqdm for progress bar
    for idx, row in tqdm(
        backstories_df.iterrows(),
        total=len(backstories_df),
        desc="Processing backstories"
    ):
        try:
            # Get story_id from matched book name
            story_id = row['matched_book_name'].lower().replace(' ', '_')
            
            # Process backstory
            result = reasoning_engine.process_backstory(
                backstory=row['content'],
                story_id=story_id,
                backstory_id=row['id']
            )
            
            reasoning_results.append(result)
            
        except Exception as e:
            logger.error(
                f"Failed to process backstory {row['id']}: {e}",
                exc_info=True
            )
            # Add empty result to maintain order
            reasoning_results.append({
                'backstory_id': row['id'],
                'claims': [],
                'verifications': [],
                'summary': f'Processing failed: {str(e)}',
                'verdict_counts': {'SUPPORT': 0, 'CONTRADICT': 0, 'NEUTRAL': 0}
            })
    
    print(f"\n✓ Processed {len(reasoning_results)} backstories\n")
    
    # Step 8: Classify Results
    print("Step 8: Classifying backstories...")
    try:
        classifications = classifier.classify_batch(reasoning_results)
        
        # Count predictions
        consistent = sum(1 for c in classifications if c['prediction'] == 1)
        inconsistent = sum(1 for c in classifications if c['prediction'] == 0)
        
        print(f"✓ Classification complete:")
        print(f"   Consistent (1): {consistent}")
        print(f"   Inconsistent (0): {inconsistent}\n")
        
    except Exception as e:
        logger.error(f"Classification failed: {e}", exc_info=True)
        print(f"ERROR: Classification failed: {e}")
        return 1
    
    # Step 9: Save Results
    print("Step 9: Saving results...")
    try:
        # Format for CSV
        csv_rows = format_results_for_csv(
            classifications,
            include_rationale=config['output']['include_rationale']
        )
        
        # Create DataFrame
        results_df = pd.DataFrame(csv_rows)
        
        # Save to CSV
        output_file = config['output']['results_file']
        results_df.to_csv(output_file, index=False)
        
        print(f"✓ Results saved to: {output_file}")
        print(f"   Total rows: {len(results_df)}\n")
        
        # Display sample results
        print("Sample results:")
        print(results_df.head(10).to_string(index=False))
        print()
        
    except Exception as e:
        logger.error(f"Failed to save results: {e}", exc_info=True)
        print(f"ERROR: Failed to save results: {e}")
        return 1
    
    # Step 10: Summary
    print("=" * 80)
    print("PIPELINE COMPLETE!")
    print("=" * 80)
    print(f"Processed: {len(backstories_df)} backstories")
    print(f"Results saved to: {output_file}")
    print()
    print("Summary:")
    print(f"  Consistent backstories: {consistent} ({consistent/len(classifications)*100:.1f}%)")
    print(f"  Inconsistent backstories: {inconsistent} ({inconsistent/len(classifications)*100:.1f}%)")
    print()
    print("Next steps:")
    print("  1. Review results.csv")
    print("  2. Check rationales for quality")
    print("  3. Submit to competition platform")
    print("=" * 80)
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
