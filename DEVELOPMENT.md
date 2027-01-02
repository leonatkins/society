# Society — Development and runtime setup

## Recommended workflow

Use local Codex for development on both computers, GitHub as the source of truth for shared code, and LM Studio for local model inference. The recommended development model is GPT-6.3 Astra at Medium reasoning, if available in the Codex model picker. That is the coding model, not the model running inside Society.

Leon directs architecture, priorities, and acceptance criteria; AI implements and tests approved plans. See [AGENTS.md](AGENTS.md) for the collaboration rules and [ROADMAP.md](ROADMAP.md) for the current milestone.

```text
MacBook Air: society/ (development)
                    ↕ GitHub
Windows PC:  society/ (development)
                    ↓ tested, committed version
             society-run/ (stable simulation)
                    ↕
             LM Studio on Windows (local inference)
```

## macOS — MacBook Air

The existing repository is located at `~/dev/society`. Open that folder in local Codex or VS Code. Do not clone over an existing working directory.

For a fresh environment, install Python 3.13 and Git, then run:

```bash
cd ~/dev/society
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Select `.venv` as the Python interpreter in VS Code. Configure `.env` locally with the selected LM Studio server URL, model ID, and server-appropriate API key. If LM Studio runs on the Mac, use `http://localhost:1234/v1` when it is configured on port 1234. If inference runs on the Windows PC, use its reachable, authorized private-network endpoint instead; do not expose the server publicly just to develop remotely.

Run the tests before starting a live simulation:

```bash
python -m unittest discover -s tests -v
python main.py
```

Stop the simulation with `Ctrl+C`. Mocked tests do not need an active model server. Live execution does.

## Windows — development PC

The intended Windows machine has an RTX 5080, 64 GB of RAM, and a Ryzen 7 9800X3D. Use the GPU for LM Studio inference while Codex works on the Python repository. The exact performance and number of concurrently processed agent requests depend on the model, inference server settings, and available resources.

Install Git, Python 3.13, Codex, and LM Studio. In PowerShell, create two sibling checkouts (only clone into directories that do not already contain a checkout):

```powershell
New-Item -ItemType Directory -Force "$HOME\dev" | Out-Null
Set-Location "$HOME\dev"
git clone https://github.com/leonatkins/society.git society
git clone https://github.com/leonatkins/society.git society-run
```

### Development checkout: `society`

```powershell
Set-Location "$HOME\dev\society"
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open this directory in local Codex. Configure its `.env` using LM Studio's local server URL, model ID, and appropriate API key. Select its virtual environment in VS Code if using the editor.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use this checkout for planning, implementation, tests, debugging, commits, and short live experiments. Do not run two live simulations unintentionally.

### Stable runtime checkout: `society-run`

```powershell
Set-Location "$HOME\dev\society-run"
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Configure this checkout's own `.env` with the local LM Studio endpoint (typically `http://localhost:1234/v1`), the loaded model ID, and the server-appropriate API key. Start LM Studio's OpenAI-compatible server and load a model supporting tool calling. Then use a separate PowerShell window to run the simulation:

```powershell
.\.venv\Scripts\python.exe main.py
```

This is the stable copy: do not open it as the Codex development workspace or make feature edits in it. Its running Python process and log file are independent of the development checkout. Both checkouts can use the same LM Studio server, but live inference workloads will compete for server resources.

## Controlling simulation speed

Set `MIN_INFERENCE_INTERVAL=5.0` in the runtime checkout's `.env`, for example, to space each agent's application-level inference-request starts by at least five seconds. The default is `0.0` (no extra pacing). Restart Society after changing configuration. This interval applies independently to each agent, including tool follow-ups; it does not change the host clock or rate-limit SDK-internal retries. Messages wake waiting agents, but their next requests still respect the interval. Longer inference or sleep durations already count toward the interval.

## Switching computers

1. Run tests and review the changes on the active development machine.
2. Commit the accepted milestone and push to GitHub. Use VS Code Source Control if preferred.
3. On the other machine, confirm that its development checkout has no uncommitted work, then pull the latest changes.

```bash
git status --short
git pull --ff-only
```

If the pull cannot fast-forward or there are local changes, stop and resolve them before continuing. Do not force-push or overwrite another checkout. Keep `.venv`, `.env`, and `society.log` local to each directory; they are not synchronized through Git. Codex conversation history is not synchronized by Git either. The repository documentation provides the durable project context.

## Deploying a new stable simulation version

Only update the runtime checkout after approving and pushing a tested version to `main`. Keep the running simulation stopped during the update; it does not hot-reload changes. Currently restarting loses agent conversation histories and pending inbox messages because they are held in memory.

In the runtime PowerShell window, stop the simulation with `Ctrl+C`, then:

```powershell
Set-Location "$HOME\dev\society-run"
git status --short
git pull --ff-only origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
git rev-parse HEAD
```

If the checkout is clean and the tests pass, restart `main.py`. Record the displayed commit SHA when comparing simulation runs. `society.log` contains agent conversation content and debug information; preserve it separately if needed and never commit it. The runtime configuration and logs remain local across Git updates.

## Daily development cycle

1. Leon selects the milestone and provides design guidance.
2. Codex proposes an implementation plan, including tradeoffs and acceptance criteria.
3. Leon approves or revises the plan.
4. Codex implements and tests in the development checkout.
5. Leon reviews results and gives feedback.
6. Commit and push the accepted changes; update the stable runtime only when ready to observe the new behavior.

The Windows setup is a proposed configuration, not a claim that the machine or its runtime checkout has already been configured.
