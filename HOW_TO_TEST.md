# 🧪 Testing Guide - Step by Step

## How to Test Your System

---

## ⚠️ FIRST: Add Your OpenAI API Key

Before any testing, you MUST add your API key to the `.env` file:

1. **Get your API key:**
   - Visit: https://platform.openai.com/api-keys
   - Sign in (or create account)
   - Click "Create new secret key"
   - Copy the key (starts with `sk-`)

2. **Update `.env` file:**
   - Open: `Track-A/.env`
   - Find the line: `OPENAI_API_KEY=your_openai_api_key_here`
   - Replace with: `OPENAI_API_KEY=sk-your-actual-key-here`
   - Save the file

---

## Test Level 1: Quick Validation (2 minutes)

### Test 1.1: API Key Loaded

```powershell
.\venv\Scripts\python.exe -c "from src.utils import load_environment; load_environment(); print('✓ API key loaded!')"
```

**Expected:** `✓ API key loaded!`  
**If fails:** Check that your API key is correctly added to `.env`

---

### Test 1.2: Configuration Valid

```powershell
.\venv\Scripts\python.exe -c "from src.utils import load_config; config = load_config(); print('✓ Config loaded'); print(f'Model: {config[\"llm\"][\"model\"]}')"
```

**Expected:**
```
✓ Config loaded
Model: gpt-4o-mini
```

---

### Test 1.3: Data Files Present

```powershell
.\venv\Scripts\python.exe -c "from pathlib import Path; narratives = list(Path('data/narratives').glob('*.txt')); print(f'✓ Found {len(narratives)} narrative files'); import pandas as pd; df = pd.read_csv('data/backstories/backstories.csv'); print(f'✓ Found {len(df)} backstories')"
```

**Expected:**
```
✓ Found 2 narrative files
✓ Found 139 backstories
```

---

## Test Level 2: Module Testing (5 minutes)

### Test 2.1: Data Ingestion

```powershell
.\venv\Scripts\python.exe -c "from src.utils import *; from src.ingest import ingest_data; setup_logging(verbose=False); load_environment(); config = load_config(); narratives, backstories = ingest_data(config); print(f'✓ Ingested {len(narratives)} narratives'); print(f'✓ Ingested {len(backstories)} backstories')"
```

**Expected:**
```
✓ Ingested 2 narratives
✓ Ingested 139 backstories
```

**Time:** ~5 seconds

---

### Test 2.2: Text Chunking

```powershell
.\venv\Scripts\python.exe -c "from src.utils import *; from src.ingest import ingest_data; from src.chunk import chunk_narratives; setup_logging(verbose=False); load_environment(); config = load_config(); narratives, _ = ingest_data(config); chunks_dict = chunk_narratives(narratives, config); total = sum(len(c) for c in chunks_dict.values()); print(f'✓ Created {total} chunks')"
```

**Expected:**
```
✓ Created 200-400 chunks
```

**Time:** ~10 seconds

---

### Test 2.3: Embedding Test (requires API key & costs ~$0.01)

```powershell
.\venv\Scripts\python.exe -c "from src.embed import EmbeddingGenerator; import os; gen = EmbeddingGenerator(cache_dir='data/cache'); emb = gen.embed_text('This is a test'); print(f'✓ Embedding shape: {emb.shape}'); print('✓ Embedding generation works!')"
```

**Expected:**
```
✓ Embedding shape: (1536,)
✓ Embedding generation works!
```

**Time:** ~2 seconds  
**Cost:** ~$0.001

---

## Test Level 3: Small Sample Test (10 minutes, ~$1-2)

Test with just 3 backstories to verify the full pipeline:

```powershell
.\venv\Scripts\python.exe test_quick.py
```

**What this does:**
- Processes only 3 backstories (instead of 139)
- Tests the complete pipeline
- Shows sample predictions and rationales

**Expected output:**
```
QUICK TEST - Processing 3 Backstories
...
TEST RESULTS
Story ID: 1
Prediction: 1 (CONSISTENT)
Rationale: Backstory is CONSISTENT with the narrative...
...
✓ QUICK TEST COMPLETE!
```

**Time:** ~5-10 minutes  
**Cost:** ~$1-2

---

## Test Level 4: Full System Test (30 minutes, ~$3-6)

Run the complete system on all 139 backstories:

```powershell
.\venv\Scripts\python.exe run.py
```

**What this does:**
- Processes all 139 backstories
- Generates complete `results.csv`
- Ready for competition submission

**Expected output:**
```
PATHWAY NARRATIVE REASONING SYSTEM
...
Step 7: Processing backstories...
Processing backstories: 100%|████████| 139/139
...
PIPELINE COMPLETE!
Results saved to: results.csv
```

**Time:** ~15-30 minutes (first run), ~5-10 minutes (cached)  
**Cost:** ~$3-6 (first run), ~$2-3 (subsequent runs)

---

## Verify Results

After running, check the output:

```powershell
# View first few results
.\venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_csv('results.csv'); print(df.head(10))"

# Count predictions
.\venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_csv('results.csv'); print(f'Total: {len(df)}'); print(f'Consistent (1): {(df[\"prediction\"]==1).sum()}'); print(f'Inconsistent (0): {(df[\"prediction\"]==0).sum()}')"

# View a sample rationale
.\venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_csv('results.csv'); print('\nSample Rationale:'); print(df.iloc[0]['rationale'])"
```

---

## Common Issues & Solutions

### Issue: "OPENAI_API_KEY not found"

**Solution:** Add your API key to `.env` file

```powershell
# Check if .env exists
Get-Content .env

# If it shows "your_openai_api_key_here", replace it with your actual key
```

---

### Issue: "Rate limit exceeded"

**Solution:** Wait a few minutes or reduce batch size

Edit `config.yaml`:
```yaml
embedding:
  batch_size: 50  # Reduce from 100
```

---

### Issue: "Out of memory"

**Solution:** Reduce chunk size or top_k

Edit `config.yaml`:
```yaml
chunking:
  target_tokens: 600  # Reduce from 800

retrieval:
  top_k: 3  # Reduce from 5
```

---

### Issue: All predictions are 1 or all are 0

**Solution:** This might be expected depending on the data. Check sample rationales:

```powershell
.\venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_csv('results.csv'); print(df[['story_id', 'prediction', 'rationale']].head())"
```

---

## Testing Checklist

Before submitting to competition:

- [ ] Test 1.1: API key loads ✓
- [ ] Test 1.2: Config loads ✓
- [ ] Test 1.3: Data files present ✓
- [ ] Test 2.1: Ingestion works ✓
- [ ] Test 2.2: Chunking works ✓
- [ ] Test 2.3: Embeddings work ✓
- [ ] Test 3: Quick test (3 backstories) passes ✓
- [ ] Test 4: Full system (139 backstories) completes ✓
- [ ] `results.csv` has 139 rows ✓
- [ ] Predictions are reasonable (mix of 0 and 1) ✓
- [ ] Rationales cite evidence ✓

---

## Quick Command Reference

```powershell
# Activate environment
.\venv\Scripts\activate

# Quick validation
.\venv\Scripts\python.exe -c "from src.utils import load_environment; load_environment(); print('✓ Ready!')"

# Quick test (3 backstories)
.\venv\Scripts\python.exe test_quick.py

# Full run (139 backstories)
.\venv\Scripts\python.exe run.py

# Check results
.\venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_csv('results.csv'); print(f'{len(df)} predictions generated')"
```

---

## 🎯 Recommended Testing Sequence

1. **Start here:** Test 1.1 (verify API key)
2. **Then:** Test 2.1, 2.2, 2.3 (verify modules)
3. **Next:** Test 3 (quick test with 3 backstories)
4. **Finally:** Test 4 (full system)

**Total time:** ~45 minutes  
**Total cost:** ~$4-8

---

**Once all tests pass, you're ready to submit `results.csv` to the competition! 🏆**
