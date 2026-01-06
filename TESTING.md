# Testing & Validation Guide

## Ensuring System Quality

---

## Quick Validation Checklist

Before submitting to the competition, verify:

- [ ] All dependencies installed
- [ ] API key configured
- [ ] Narrative files present and complete
- [ ] System runs without errors
- [ ] `results.csv` generated
- [ ] Predictions look reasonable
- [ ] Rationales are evidence-based

---

## 1. Installation Validation

### Test: Dependencies Installed

```powershell
# Activate environment
.\venv\Scripts\activate

# Check key packages
python -c "import pathway; print('Pathway:', pathway.__version__)"
python -c "import openai; print('OpenAI:', openai.__version__)"
python -c "import faiss; print('FAISS: OK')"
python -c "import pandas; print('Pandas:', pandas.__version__)"
```

**Expected:** All imports succeed, versions printed

---

## 2. Configuration Validation

### Test: Environment Variables

```powershell
python -c "from src.utils import load_environment; load_environment(); print('✓ API key loaded')"
```

**Expected:** No errors, confirmation message

### Test: Config File

```powershell
python -c "from src.utils import load_config; config = load_config(); print('✓ Config loaded'); print('Model:', config['llm']['model'])"
```

**Expected:** Config loaded, model name printed

---

## 3. Data Validation

### Test: Narratives Present

```powershell
python -c "from pathlib import Path; files = list(Path('data/narratives').glob('*.txt')); print(f'Found {len(files)} narrative files'); [print(f'  - {f.name}') for f in files]"
```

**Expected:** 2 files listed

### Test: Backstories CSV

```powershell
python -c "import pandas as pd; df = pd.read_csv('data/backstories/backstories.csv'); print(f'✓ Loaded {len(df)} backstories')"
```

**Expected:** 139 backstories loaded

---

## 4. Module Testing

### Test: Ingestion

```powershell
python -c "from src.utils import *; from src.ingest import ingest_data; setup_logging(); load_environment(); config = load_config(); narratives, backstories = ingest_data(config); print(f'✓ Ingested {len(narratives)} narratives, {len(backstories)} backstories')"
```

**Expected:** Narratives and backstories loaded

### Test: Chunking

```powershell
python src/chunk.py
```

**Expected:** Chunks created, statistics printed

### Test: Embedding (requires API key)

```powershell
python -c "from src.embed import EmbeddingGenerator; gen = EmbeddingGenerator(cache_dir='data/cache'); import numpy as np; emb = gen.embed_text('test'); print(f'✓ Embedding shape: {emb.shape}')"
```

**Expected:** Embedding shape (1536,)

---

## 5. End-to-End Testing

### Test: Full Pipeline (Small Sample)

Create a test script `test_sample.py`:

```python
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

# Setup
setup_logging(verbose=True)
load_environment()
config = load_config()

# Ingest
narratives, backstories_df = ingest_data(config)

# Take only first 3 backstories for testing
test_df = backstories_df.head(3)

# Chunk
chunks_dict = chunk_narratives(narratives, config)

# Embed
vector_store, generator = build_vector_store(chunks_dict, config)

# Retrieve
retriever = create_retriever(vector_store, generator, config)

# Reason
reasoning_engine = create_reasoning_engine(retriever, config)

# Process one backstory
test_row = test_df.iloc[0]
result = reasoning_engine.process_backstory(
    backstory=test_row['content'],
    story_id=test_row['matched_book_name'].lower().replace(' ', '_'),
    backstory_id=test_row['id']
)

# Classify
classifier = Classifier()
classification = classifier.classify(result)

print("\n" + "="*60)
print("TEST RESULT")
print("="*60)
print(f"Story ID: {classification['story_id']}")
print(f"Prediction: {classification['prediction']}")
print(f"\nRationale:\n{classification['rationale']}")
print("="*60)
print("\n✓ End-to-end test PASSED")
```

Run:

```powershell
python test_sample.py
```

**Expected:** One backstory processed, prediction and rationale printed

---

## 6. Output Validation

### Test: Results CSV Format

After running `python run.py`, validate output:

```powershell
python -c "import pandas as pd; df = pd.read_csv('results.csv'); print('Columns:', list(df.columns)); print('Rows:', len(df)); print('Predictions:', df['prediction'].value_counts().to_dict())"
```

**Expected:**
- Columns: `['story_id', 'prediction', 'rationale']`
- Rows: 139
- Predictions: Mix of 0 and 1

### Test: Prediction Distribution

```powershell
python -c "import pandas as pd; df = pd.read_csv('results.csv'); consistent = (df['prediction'] == 1).sum(); inconsistent = (df['prediction'] == 0).sum(); print(f'Consistent: {consistent} ({consistent/len(df)*100:.1f}%)'); print(f'Inconsistent: {inconsistent} ({inconsistent/len(df)*100:.1f}%)')"
```

**Expected:** Reasonable distribution (not all 0 or all 1)

---

## 7. Quality Checks

### Manual Review: Sample Rationales

```powershell
python -c "import pandas as pd; df = pd.read_csv('results.csv'); print(df[['story_id', 'prediction', 'rationale']].head(5).to_string())"
```

**Check:**
- Rationales cite specific evidence
- Contradictions are clearly explained
- Language is coherent

### Check: Claim Extraction Quality

Add to `test_sample.py`:

```python
# After reasoning_engine.process_backstory()
print("\nExtracted Claims:")
for i, claim in enumerate(result['claims'][:5], 1):
    print(f"{i}. {claim}")

print("\nVerifications:")
for i, v in enumerate(result['verifications'][:5], 1):
    print(f"\n{i}. {v['claim']}")
    print(f"   Verdict: {v['verdict']}")
    print(f"   Reasoning: {v['reasoning'][:100]}...")
```

**Check:**
- Claims are atomic and specific
- Verdicts are justified
- Reasoning cites evidence

---

## 8. Performance Testing

### Test: Processing Speed

```powershell
Measure-Command { python run.py }
```

**Expected:**
- First run: 10-30 minutes
- Subsequent runs: 5-10 minutes (with caching)

### Test: Cache Effectiveness

```powershell
# First run
python run.py

# Check cache
Get-ChildItem data/cache

# Second run (should be faster)
Measure-Command { python run.py }
```

**Expected:** Second run significantly faster

---

## 9. Error Handling Testing

### Test: Missing API Key

```powershell
# Temporarily rename .env
Rename-Item .env .env.backup

# Try to run
python run.py

# Should fail with clear error message
# Restore .env
Rename-Item .env.backup .env
```

**Expected:** Clear error message about missing API key

### Test: Missing Narrative

```powershell
# Temporarily rename a narrative
Rename-Item data/narratives/in_search_of_the_castaways.txt data/narratives/in_search_of_the_castaways.txt.backup

# Try to run
python run.py

# Should fail with clear error
# Restore file
Rename-Item data/narratives/in_search_of_the_castaways.txt.backup data/narratives/in_search_of_the_castaways.txt
```

**Expected:** Clear error about missing narrative file

---

## 10. Reproducibility Testing

### Test: Deterministic Output

```powershell
# Run twice
python run.py
Copy-Item results.csv results_run1.csv

python run.py
Copy-Item results.csv results_run2.csv

# Compare
python -c "import pandas as pd; df1 = pd.read_csv('results_run1.csv'); df2 = pd.read_csv('results_run2.csv'); print('Identical:', df1.equals(df2))"
```

**Expected:** `Identical: True` (with temperature=0.0)

---

## 11. Competition Compliance Checks

### ✅ Pathway Usage

```powershell
# Verify Pathway is imported and used
Select-String -Path src/ingest.py -Pattern "import pathway"
```

**Expected:** Pathway import found

### ✅ Evidence-Based Reasoning

```powershell
# Check that rationales reference evidence
python -c "import pandas as pd; df = pd.read_csv('results.csv'); has_evidence = df['rationale'].str.contains('evidence|Evidence|CLAIM|claim').sum(); print(f'{has_evidence}/{len(df)} rationales mention evidence')"
```

**Expected:** Most rationales mention evidence

### ✅ Long Document Handling

```powershell
# Verify chunking handles long texts
python -c "from src.utils import *; from src.ingest import ingest_data; from src.chunk import chunk_narratives; setup_logging(); config = load_config(); narratives, _ = ingest_data(config); chunks_dict = chunk_narratives(narratives, config); total = sum(len(c) for c in chunks_dict.values()); print(f'Total chunks: {total}'); print('✓ Long documents handled' if total > 50 else '✗ Too few chunks')"
```

**Expected:** 100+ chunks total

---

## 12. Debugging Tips

### Enable Verbose Logging

In `config.yaml`:

```yaml
system:
  verbose: true
```

### Check Individual Modules

Each module has a `__main__` block for standalone testing:

```powershell
python src/ingest.py
python src/chunk.py
python src/embed.py
python src/retrieve.py
python src/reason.py
python src/classify.py
```

### Inspect Intermediate Results

Modify `run.py` to save intermediate outputs:

```python
# After reasoning phase
import json
with open('data/output/reasoning_results.json', 'w') as f:
    json.dump(reasoning_results, f, indent=2)
```

---

## 13. Common Issues & Solutions

### Issue: "All predictions are 1"

**Possible Causes:**
- LLM is too lenient
- Retrieval not finding contradictory evidence
- Claims not specific enough

**Solutions:**
- Review sample rationales
- Check if contradictory backstories exist in data
- Adjust `retrieval.top_k` to retrieve more evidence

### Issue: "All predictions are 0"

**Possible Causes:**
- LLM is too strict
- Retrieval returning irrelevant chunks
- Similarity threshold too low

**Solutions:**
- Increase `retrieval.similarity_threshold`
- Review claim extraction quality
- Check if narratives are properly loaded

### Issue: "Rationales are generic"

**Possible Causes:**
- Not enough evidence retrieved
- LLM not citing specific passages

**Solutions:**
- Increase `retrieval.top_k`
- Modify verification prompt to require citations
- Use a more capable model (gpt-4)

---

## 14. Final Pre-Submission Checklist

Before submitting to competition:

- [ ] Full pipeline runs without errors
- [ ] All 139 backstories processed
- [ ] `results.csv` has correct format
- [ ] Predictions are reasonable (not all 0 or all 1)
- [ ] Rationales cite specific evidence
- [ ] No placeholder text in narratives
- [ ] Pathway is demonstrably used
- [ ] Code is well-documented
- [ ] README is complete

---

## 15. Submission Validation

### Final Test Run

```powershell
# Clean cache (optional, for fresh run)
Remove-Item -Recurse -Force data/cache/*

# Full run
python run.py

# Validate output
python -c "import pandas as pd; df = pd.read_csv('results.csv'); assert len(df) == 139, 'Wrong number of rows'; assert set(df.columns) == {'story_id', 'prediction', 'rationale'}, 'Wrong columns'; assert df['prediction'].isin([0, 1]).all(), 'Invalid predictions'; print('✓ results.csv is valid for submission')"
```

**Expected:** Validation passes

---

**Your system is now thoroughly tested and ready for competition! 🏆**
