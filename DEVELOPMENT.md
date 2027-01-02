# Society — Development and runtime setup

## Workflow

Use local Codex on both computers, GitHub for code synchronization, and LM Studio for the simulated agents' inference; see [AGENTS.md](AGENTS.md) for Leon's orchestration rules and [ROADMAP.md](ROADMAP.md) for the current milestone.

| Coding model | Recommended use |
| --- | --- |
| GPT-6.2 Sol Medium | Daily planning, coding, tests, routine debugging, documentation |
| GPT-6.3 Astra Medium | Complex architecture, difficult debugging, critical reviews |

Use Sol for most tasks and Astra for difficult ones (suggested 80/20 split); Astra Medium is the single-model alternative if quality outweighs usage. These are coding models, not the LM Studio model running Society. ChatGPT is optional for supplementary discussion.

## macOS — MacBook Air

Open `~/dev/society` in Codex; do not clone over the existing checkout. Install Git and Python 3.13, then prepare a fresh environment:

```bash
cd ~/dev/society
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Configure `.env` with the LM Studio endpoint, model ID, and appropriate API key. Use `http://localhost:1234/v1` for a local server on port 1234 or an authorized private-network endpoint when using the PC remotely. Select `.venv` in VS Code if needed.

```bash
python -m unittest discover -s tests -v
python main.py
```

## Windows — PC (proposed setup)

Install Git, Python 3.13, Codex, and LM Studio. Use the RTX 5080 for inference while developing in a separate checkout. Clone only if the directories do not already exist:

```powershell
New-Item -ItemType Directory -Force "$HOME\dev" | Out-Null
Set-Location "$HOME\dev"
git clone https://github.com/leonatkins/society.git society
git clone https://github.com/leonatkins/society.git society-run
```

Prepare each checkout independently:

```powershell
foreach ($folder in @("society", "society-run")) {
    Set-Location "$HOME\dev\$folder"
    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if (-not (Test-Path .env)) { Copy-Item .env.example .env }
}
```

Configure both `.env` files with the local LM Studio endpoint, loaded model ID and appropriate API key. Open `society` in Codex for development and tests; keep `society-run` for approved stable versions, not feature edits. Start LM Studio and load a tool-capable model, then run the simulation in its own terminal:

```powershell
Set-Location "$HOME\dev\society-run"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py
```

Do not accidentally run two live simulations: they would compete for inference resources. Actual throughput depends on the model, server settings, and hardware.

## Simulation control

Set `MIN_INFERENCE_INTERVAL=5.0` in `.env` to space each agent's inference-request starts by at least five seconds (default `0.0`); restart to apply. This includes tool follow-ups, but not SDK-internal retries or simulated time. Incoming messages interrupt waits without bypassing pacing; long inference or sleep durations count toward the interval. Use `rich.highlighter.NullHighlighter()` if disabling Rich's automatic highlighting is desired; `None` uses the default.

## Synchronization and deployment

Review and test, then commit and push accepted changes with Leon's approval. On the other computer, verify a clean checkout before pulling:

```bash
git status --short
git pull --ff-only
```

Do not overwrite local changes or diverging history. Git synchronizes repository files, not `.env`, `.venv`, runtime logs, or AI conversation history.

Update the stable Windows runtime only after a tested version reaches `main`; stop the existing process with `Ctrl+C` first, because there is no hot reload or durable agent memory yet:

```powershell
Set-Location "$HOME\dev\society-run"
git status --short
git pull --ff-only origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
git rev-parse HEAD
```

Restart `main.py` only if the checkout is clean and tests pass. Record the commit SHA for comparisons; retain private logs locally, never in Git.

Normal tests require configuration but not a live model. In the attached ChatGPT environment, a missing SOCKS proxy dependency (`socksio`) previously prevented SDK import; mocked SDK initialization was used as a disclosed offline fallback, not as proof of live behavior. Do not bypass environment restrictions.
