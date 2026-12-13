# PageProof Pro

A document QA project for comparing study material. Inspect page-level evidence, test follow-ups, and flag conflicting numbers before relying on an answer.

## Start on Windows

1. Install 64-bit Python 3.12 with the Python launcher. Extract this archive into a fresh, short path such as C:\Projects\PageProof. Open the directory containing start-pro.bat. Avoid merging old virtual environments.
2. Optional AI answers require an [OpenRouter key](https://openrouter.ai/keys). Copy .env.example to .env and fill in OPENROUTER_API_KEY. Without a key you can still use local search and conflict checks. Keep secrets outside Git.
3. Run ` .\start-pro.bat ` from PowerShell. It sets up CPU PyTorch and advanced.txt in .venv on first use, creates .env if missing and overrides RAG_MODE to hybrid for this process. After dependency changes remove .venv\pro.ready to reinstall.
4. Open http://127.0.0.1:8000 and leave the terminal running. Upload demo.pdf and ask "Which protocol resends missing packets?" Expect TCP on page 2. The first query downloads two models and may take several minutes. Check that the mode reads Hybrid. Stop with Ctrl+C.
5. To test conversation, ask "What is TCP?" followed by "How does it work?" New chat clears the tab's recent turns. For a conflict demo upload both files in samples, one at a time, then ask "When is the project due?" Check the two March dates.
6. For a lighter setup use the commands below from the extracted folder. The default in .env.example is lite. Lite retains keyword search, memory, conflict checks and optional OpenRouter generation.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

On Linux use Python 3.12 in a virtual environment, run sh build-pro.sh and then RAG_MODE=hybrid python app.py. Ensure SQLite has FTS5. For offline use after initial download, set HF_HUB_OFFLINE=1. EMBED_MODEL and RANK_MODEL can point to local model directories.

## Architecture

```mermaid
flowchart TD
  A[PDF or UTF-8 TXT or MD] --> B[Page chunks in SQLite]
  B --> C[BM25]
  B --> D[MiniLM embeddings]
  D --> E[Chroma cosine search]
  F[Question with follow-up context] --> C
  F --> E
  C --> G[Reciprocal rank fusion]
  E --> G
  G --> H[Cross-encoder reranking]
  H --> I[Top five excerpts]
  I --> J[Source cards and conflict warnings]
  I --> K[Optional OpenRouter generation]
  K --> L[Citation ID checks]
```

- rag.py stores extracted text in notes.db. Each page uses up to 180 words per chunk with 30-word overlap. Replacing a filename is transactional. Use trusted, unlocked text PDFs under 5 MB. Scans need OCR first.
- hybrid.py runs sentence-transformers/all-MiniLM-L6-v2 on CPU. A process-local Chroma collection synchronizes by content hash on each hybrid query. SQLite persists text. Vectors rebuild after restart. Use one worker for this small shared workspace.
- BM25 and cosine search each contribute up to 15 candidates. Cosine similarity below 0.22 is excluded from the dense branch. Reciprocal rank fusion with constant 60 selects up to 12 for cross-encoder/ms-marco-MiniLM-L-6-v2. Scores order passages and are not confidence percentages. Models may truncate long passages.
- index.html keeps three question and answer pairs in tab memory. Simple follow-up cues append the previous question to retrieval. Clearing, refreshing or changing the document list resets memory. When AI is enabled, recent turns, question, filenames and excerpts go to OpenRouter and its provider. Avoid sensitive files. Generation uses openrouter/free, subject to availability. Verify claims since citation IDs alone cannot establish accuracy.
- checks.py compares retrieved sentences across files for different numbers or explicit not/never with otherwise matching wording. It can miss paraphrases and flag different versions of a policy. Read both pages. It does not audit the entire collection.
- app.py serves local HTTP. hosted.py handles password-protected WSGI deployment. POST /upload takes name and base64 data, /remove takes name, /list takes {}, /ask takes question, online and history. Never expose app.py to the internet.

## Reproduce the retrieval evaluation

Run .\evaluate.bat after setup. It collects demo page IDs with benchmark.py, installs RAGAS 0.4.4 in a separate .eval environment and runs evaluate.py. Isolation avoids model dependency conflicts. On Linux run python benchmark.py in the advanced environment, then install evaluation.txt with pip -r and run python evaluate.py in a separate Python 3.12 environment. The pinned RAGAS version may issue deprecation warnings for its ID-based metrics.

| Six demo queries | Mean precision at 2 | Mean recall at 2 |
| --- | ---: | ---: |
| BM25 | 0.917 | 1.000 |
| Hybrid with reranking | 0.750 | 1.000 |

See retrieval.json and scores.json for each question. Precision divides relevant retrieved pages by pages returned up to two, with zero for empty results. Recall divides matching pages by expected pages. Both found every expected page. Hybrid retrieved more irrelevant pages on this tiny three-page corpus. This measures retrieval only. It cannot establish answer faithfulness or general performance. Extend the labeled cases in benchmark.py for a larger evaluation.

Run python -m unittest -v for lightweight checks. Set RUN_MODELS=1 before running tests in the advanced environment to include real retrieval, reranking and deletion. GitHub Actions runs the lightweight suite.

## Deploy from GitHub

Push the extracted contents with render.yaml at the repository root. In Render choose New → Blueprint, connect the repository, enter APP_PASSWORD (a unique random ASCII password of 20+ characters) and OPENROUTER_API_KEY as secrets, review the free service and deploy. Open the assigned HTTPS URL. Username is sri, password is your APP_PASSWORD. All visitors with credentials share files, deletion rights and model quota. Use a private window and close it after the demo. Free storage resets on sleep, restart or redeployment.

The included Blueprint runs lite. For hybrid use a machine with sufficient memory and disk for PyTorch, Chroma and both models. In a manual Web Service set Python 3.12, build command `sh build-pro.sh`, start command `gunicorn hosted:application --workers 1 --bind 0.0.0.0:$PORT --timeout 240`, health path /health, RAG_MODE=hybrid, OMP_NUM_THREADS=2 and both secrets above. Ensure downloaded model caches are available at runtime or allow first-query downloads. Larger hosts may charge. Run evaluation separately.

## Publish to GitHub

Create an empty repository named PageProof on GitHub without initializing a README. From the project folder run the following, replacing YOUR_USERNAME with your GitHub handle.

```powershell
git init
git add .
git status --short
git commit -m "Build PageProof document search and cited RAG answers"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/PageProof.git
git push -u origin main
```

Before committing, confirm .env, notes.db and .venv are absent from the staged list. Keep .env.example. Store personal source documents outside the repository. GitHub hosts the source code. Run the Python server locally to use the app.
