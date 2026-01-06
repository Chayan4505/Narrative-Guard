"""
Generate an HTML presentation report of your results
"""

import pandas as pd
from datetime import datetime

# Load results
df = pd.read_csv('results.csv')

# Calculate statistics
total = len(df)
consistent = (df['prediction'] == 1).sum()
inconsistent = (df['prediction'] == 0).sum()

# Generate HTML
html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Competition Results - Pathway Narrative Reasoning</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
        }}
        .container {{
            background: white;
            border-radius: 15px;
            padding: 40px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }}
        h1 {{
            color: #667eea;
            text-align: center;
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        .subtitle {{
            text-align: center;
            color: #666;
            font-size: 1.2em;
            margin-bottom: 40px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }}
        .stat-number {{
            font-size: 3em;
            font-weight: bold;
            margin: 10px 0;
        }}
        .stat-label {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        .section {{
            margin: 40px 0;
        }}
        .section-title {{
            color: #667eea;
            font-size: 1.8em;
            margin-bottom: 20px;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }}
        .result-card {{
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 20px;
            margin: 15px 0;
            border-radius: 5px;
        }}
        .result-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }}
        .story-id {{
            font-weight: bold;
            font-size: 1.2em;
            color: #667eea;
        }}
        .prediction {{
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: bold;
        }}
        .consistent {{
            background: #28a745;
            color: white;
        }}
        .inconsistent {{
            background: #dc3545;
            color: white;
        }}
        .rationale {{
            color: #555;
            line-height: 1.6;
            margin-top: 10px;
        }}
        .footer {{
            text-align: center;
            margin-top: 50px;
            padding-top: 20px;
            border-top: 2px solid #eee;
            color: #666;
        }}
        .badge {{
            display: inline-block;
            background: #28a745;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.9em;
            margin: 5px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏆 Competition Results</h1>
        <div class="subtitle">
            Pathway Narrative Reasoning Challenge<br>
            Kharagpur Data Science Hackathon 2026 - Track A
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Total Backstories</div>
                <div class="stat-number">{total}</div>
                <div class="stat-label">Processed</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Consistent</div>
                <div class="stat-number">{consistent}</div>
                <div class="stat-label">{consistent/total*100:.1f}%</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Inconsistent</div>
                <div class="stat-number">{inconsistent}</div>
                <div class="stat-label">{inconsistent/total*100:.1f}%</div>
            </div>
        </div>

        <div class="section">
            <div class="section-title">📊 System Capabilities</div>
            <div style="text-align: center;">
                <span class="badge">✓ Pathway Integration</span>
                <span class="badge">✓ Long Document Handling</span>
                <span class="badge">✓ Evidence-Grounded Reasoning</span>
                <span class="badge">✓ LLM-Based Verification</span>
                <span class="badge">✓ Vector Search</span>
                <span class="badge">✓ Reproducible Results</span>
            </div>
        </div>

        <div class="section">
            <div class="section-title">📝 Sample Results</div>
"""

# Add first 5 results
for idx in range(min(5, len(df))):
    row = df.iloc[idx]
    prediction_class = "consistent" if row['prediction'] == 1 else "inconsistent"
    prediction_text = "CONSISTENT" if row['prediction'] == 1 else "INCONSISTENT"
    
    # Truncate rationale for display
    rationale = row['rationale']
    if len(rationale) > 300:
        rationale = rationale[:300] + "..."
    
    html += f"""
            <div class="result-card">
                <div class="result-header">
                    <span class="story-id">Story ID: {row['story_id']}</span>
                    <span class="prediction {prediction_class}">{prediction_text}</span>
                </div>
                <div class="rationale">{rationale}</div>
            </div>
"""

html += f"""
        </div>

        <div class="section">
            <div class="section-title">📁 Output File</div>
            <p><strong>File:</strong> results.csv</p>
            <p><strong>Format:</strong> CSV with columns (story_id, prediction, rationale)</p>
            <p><strong>Rows:</strong> {total}</p>
            <p><strong>Status:</strong> <span class="badge">✓ Ready for Submission</span></p>
        </div>

        <div class="footer">
            <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>Pathway Narrative Reasoning System | Track A</p>
        </div>
    </div>
</body>
</html>
"""

# Save HTML
with open('results_report.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("✓ HTML report generated: results_report.html")
print("  Open this file in your browser to view the presentation!")
