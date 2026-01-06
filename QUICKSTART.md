# Quick Start Guide

## Pathway Narrative Reasoning System - Track A

This guide will help you get the system running in under 10 minutes.

---

## Prerequisites

✅ Python 3.10 or higher  
✅ OpenAI API key  
✅ 8GB+ RAM  
✅ Internet connection (for API calls)

---

## Step-by-Step Setup

### 1. Install Dependencies

Open PowerShell/Terminal in the `Track-A` directory and run:

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Expected time:** 2-3 minutes

---

### 2. Configure API Key

Create a `.env` file from the template:

```powershell
Copy-Item .env.example .env
```

Then edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-key-here
```

**Where to get an API key:**
- Go to https://platform.openai.com/api-keys
- Create a new secret key
- Copy and paste it into `.env`

---

### 3. Add Narrative Files

**IMPORTANT:** You need to add the full novel texts to the `data/narratives/` directory.

Download the novels from Project Gutenberg:

1. **In Search of the Castaways** by Jules Verne
   - URL: https://www.gutenberg.org/ebooks/3526
   - Save as: `data/narratives/in_search_of_the_castaways.txt`

2. **The Count of Monte Cristo** by Alexandre Dumas
   - URL: https://www.gutenberg.org/ebooks/1184
   - Save as: `data/narratives/the_count_of_monte_cristo.txt`

**How to download:**
- Click "Plain Text UTF-8" on Project Gutenberg
- Copy the entire text
- Paste into the respective `.txt` file
- Remove Project Gutenberg header/footer (optional but recommended)

---

### 4. Verify Data Structure

Your directory should look like this:

```
Track-A/
├── data/
│   ├── narratives/
│   │   ├── in_search_of_the_castaways.txt  ← Full novel text
│   │   └── the_count_of_monte_cristo.txt   ← Full novel text
│   ├── backstories/
│   │   └── backstories.csv                  ← Already provided
│   ├── output/                              ← Auto-created
│   └── cache/                               ← Auto-created
```

---

### 5. Run the System

```powershell
python run.py
```

**What happens:**
1. Loads narratives and backstories
2. Chunks narratives into 700-1000 token segments
3. Generates embeddings (cached after first run)
4. Processes each backstory:
   - Extracts claims
   - Retrieves evidence
   - Verifies consistency
5. Saves results to `results.csv`

**Expected time:**
- First run: 10-30 minutes (depending on API speed)
- Subsequent runs: 5-10 minutes (embeddings cached)

---

## Troubleshooting

### Error: "OPENAI_API_KEY not found"

**Solution:** Check that `.env` file exists and contains your API key.

```powershell
# Verify .env exists
Get-Content .env
```

---

### Error: "No .txt files found in data/narratives"

**Solution:** Add the novel text files as described in Step 3.

---

### Error: "ModuleNotFoundError: No module named 'pathway'"

**Solution:** Ensure virtual environment is activated and dependencies are installed.

```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
```

---

### Error: "Rate limit exceeded"

**Solution:** 
- Wait a few minutes and try again
- Or add delays in `config.yaml` under `embedding.batch_size` (reduce to 50)

---

### Slow Performance

**Tips:**
- Embeddings are cached after first run (much faster on subsequent runs)
- Reduce `retrieval.top_k` in `config.yaml` (e.g., from 5 to 3)
- Use `gpt-3.5-turbo` instead of `gpt-4o-mini` in `config.yaml` (faster but less accurate)

---

## Verifying Output

After running, check `results.csv`:

```powershell
Get-Content results.csv | Select-Object -First 10
```

Expected format:

```csv
story_id,prediction,rationale
1,1,"Backstory is CONSISTENT with the narrative..."
2,0,"Backstory is INCONSISTENT with the narrative. Found 1 contradiction(s)..."
```

---

## Next Steps

1. **Review Results:** Open `results.csv` in Excel or a text editor
2. **Check Rationales:** Verify that explanations make sense
3. **Tune Parameters:** Adjust `config.yaml` if needed
4. **Submit:** Use `results.csv` for competition submission

---

## Configuration Options

Edit `config.yaml` to customize:

- **Chunking:** `chunking.target_tokens` (default: 800)
- **Retrieval:** `retrieval.top_k` (default: 5)
- **LLM Model:** `llm.model` (default: gpt-4o-mini)
- **Temperature:** `llm.temperature` (default: 0.0 for deterministic)

---

## Getting Help

If you encounter issues:

1. Check the console output for error messages
2. Review the logs (verbose mode is enabled by default)
3. Verify all files are in the correct locations
4. Ensure your OpenAI API key is valid and has credits

---

## Cost Estimation

**OpenAI API Costs (approximate):**

- Embeddings: ~$0.50-$1.00 for 139 backstories
- LLM calls: ~$2.00-$5.00 for claim extraction and verification
- **Total:** ~$3-$6 per full run

*Costs are cached, so subsequent runs are much cheaper.*

---

## Success Checklist

✅ Virtual environment activated  
✅ Dependencies installed  
✅ `.env` file configured with API key  
✅ Novel text files added to `data/narratives/`  
✅ `python run.py` completes without errors  
✅ `results.csv` generated with predictions  

---

**You're ready to go! Run `python run.py` and let the system work its magic! 🚀**
