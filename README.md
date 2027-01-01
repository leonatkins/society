# Society

Society is an experimental, local-first multi-agent simulation exploring how autonomous AI agents interact, communicate, and organize themselves in a shared environment.

The long-term goal is to observe emergent social behavior without assigning agents predetermined social roles, personalities, relationships, or objectives. Instead of scripting a society, the project aims to give agents the tools and environment needed to develop one themselves.

## Project Status

Society is currently in **Phase 1: Reliable continuous autonomy**. The prototype runs two independent, tool-enabled agents (Jupiter and Saturn) concurrently against an OpenAI-compatible inference server.

| Capability | Status |
| --- | --- |
| Independent agent identities and conversation histories | Implemented |
| Local inference and automatic function calling | Implemented |
| Concurrent, continuous agent execution | Implemented |
| Bounded inference sessions and recovery from retryable API failures | Implemented |
| Tool argument validation and inference statistics | Implemented |
| Agent-controlled sleeping and waiting | Planned |
| Inter-agent communication and shared world state | Planned |
| Persistent memory and human-agent communication | Planned |

The current agents do not communicate with each other or interact with a shared simulated world. Their only available tool retrieves the host's current local date and time. Conversation histories are retained in memory while the process runs, not persisted across restarts.

See the [development roadmap](ROADMAP.md) for the planned sequence and milestones.

## Architecture

```text
main.py
  ├── Agent: Jupiter ─┐
  └── Agent: Saturn ──┤
                     └── Concurrent agent lifecycle (asyncio)
                           └── Bounded inference session
                                 ├── OpenAI-compatible inference server
                                 ├── Tool validation and execution
                                 └── Agent conversation history
```

| File | Responsibility |
| --- | --- |
| `main.py` | Creates agents, supplies initial prompts, and runs them concurrently. |
| `agent.py` | Defines agent identities, conversation histories, continuous execution, session limits, and error recovery. |
| `inference.py` | Sends asynchronous model requests, records assistant and tool messages, and collects inference statistics. |
| `tools.py` | Defines the tool registry, validates tool arguments, and executes registered functions. |
| `config.py` | Loads and validates environment-based configuration. |
| `tests/` | Contains automated tests for agent behavior. |
| `.env.example` | Provides an environment configuration template. |
| `requirements.txt` | Lists pinned Python dependencies. |

### Agent lifecycle

An agent's `run()` method repeatedly calls `run_inference_session()`. Each session requests a response from the model, executes any requested function calls, and continues until one of three outcomes occurs:

| Outcome | Meaning |
| --- | --- |
| `COMPLETED` | The model returns a response without tool calls. |
| `LIMIT` | The session reaches its limit of 10 successful inference calls while the model is still requesting tools. |
| `FAILED` | The configured consecutive retryable inference failure limit is reached. |

After a completed or limited session, the agent waits one second before starting another. After a failed session, it waits five seconds. These are currently fixed lifecycle delays, not agent-controlled actions. Unexpected errors are not silently swallowed.

Asynchronous execution allows one agent to make progress while another is awaiting inference or recovering from a retryable failure. Actual simultaneous model processing depends on the inference server and available hardware.

## Getting Started

### Prerequisites

- Python 3.13
- An OpenAI-compatible inference server, such as LM Studio
- A language model supporting function calling

### Installation

```bash
python -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

Or on Windows using PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` in the project root, then configure it for your inference server.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `LM_STUDIO_BASE_URL` | Required | OpenAI-compatible API base URL, e.g. `http://localhost:1234/v1`. |
| `LM_STUDIO_API_KEY` | Required | API key or server-appropriate placeholder for a local server that does not require authentication. |
| `LM_STUDIO_MODEL_ID` | Required | Model identifier exposed by the inference server. |
| `MAX_RETRIES` | `2` | Maximum additional attempts by the OpenAI SDK for retryable requests. |
| `INFERENCE_TIMEOUT` | `120.0` | Inference request timeout in seconds. |
| `MAX_CONSECUTIVE_FAILURES` | `3` | Consecutive retryable failures allowed per inference session before it returns `FAILED`. |
| `INFERENCE_RECOVERY_DELAY` | `5.0` | Delay in seconds between retryable failures within a session. |

The SDK-level retry configuration is separate from agent-level recovery. Successful inference calls reset the agent's consecutive failure counter.

Never commit your `.env` file or expose API keys.

### Running the simulation

Start the inference server, load the configured model, and run:

```bash
python main.py
```

The two agents will continuously request responses and print model output, inference latency, token counts, and effective generation speed when available. Press `Ctrl+C` to stop the process.

### Running tests

After installing dependencies and setting the configuration variables above, run:

```bash
python -m unittest discover -s tests -v
```

The agent tests mock inference and do not require a running model server. They cover recovery, inference budgets, failure limits, concurrent progress, cancellation, unexpected exception propagation, and continuous execution. Tests can also be discovered through the VS Code Testing view.

## Design Principles

- **Autonomy:** Agents independently determine their actions within the capabilities provided to them.
- **Equality:** Agents begin without predetermined social roles or hierarchies.
- **Emergence:** Social structures develop through interaction rather than scripted behavior.
- **Isolation:** Each agent maintains its own conversation history and state.
- **Transparency:** Agent actions and interactions should be observable.
- **Local-first:** Prioritize local inference and infrastructure without requiring paid APIs.
- **Extensibility:** Introduce capabilities incrementally while maintaining an understandable architecture.
