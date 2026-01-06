"""
Quick test script - processes only 3 backstories
Run this to test the full pipeline without processing all 139 backstories
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from src.utils import *
from src.ingest import ingest_data
from src.chunk import chunk_narratives
from src.embed import build_vector_store
from src.retrieve import create_retriever
from src.reason import create_reasoning_engine
from src.classify import Classifier
import pandas as pd

print("="*60)
print("QUICK TEST - Processing 3 Backstories")
print("="*60)

# Setup
setup_logging(verbose=True)
load_environment()
config = load_config()

# Ingest
print("\n1. Ingesting data...")
narratives, backstories_df = ingest_data(config)

# Take only first 3 backstories
test_df = backstories_df.head(3)
print(f"   Testing with {len(test_df)} backstories")

# Chunk
print("\n2. Chunking narratives...")
chunks_dict = chunk_narratives(narratives, config)

# Embed
print("\n3. Building vector store (this may take a minute)...")
vector_store, generator = build_vector_store(chunks_dict, config)

# Retrieve
print("\n4. Creating retriever...")
retriever = create_retriever(vector_store, generator, config)

# Reason
print("\n5. Creating reasoning engine...")
reasoning_engine = create_reasoning_engine(retriever, config)

# Process backstories
print("\n6. Processing backstories...")
results = []
for idx, row in test_df.iterrows():
    print(f"\n   Processing backstory {row['id']}...")
    story_id = row['matched_book_name'].lower().replace(' ', '_')
    
    result = reasoning_engine.process_backstory(
        backstory=row['content'],
        story_id=story_id,
        backstory_id=row['id']
    )
    results.append(result)

# Classify
print("\n7. Classifying...")
classifier = Classifier()
classifications = classifier.classify_batch(results)

# Display results
print("\n" + "="*60)
print("TEST RESULTS")
print("="*60)

for classification in classifications:
    print(f"\nStory ID: {classification['story_id']}")
    print(f"Prediction: {classification['prediction']} ({'CONSISTENT' if classification['prediction'] == 1 else 'INCONSISTENT'})")
    print(f"Rationale: {classification['rationale'][:200]}...")
    print("-"*60)

print("\n✓ QUICK TEST COMPLETE!")
print("\nIf this worked, you're ready to run the full system with:")
print("  python run.py")
