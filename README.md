# Society

Society is an experimental multi-agent simulation exploring how autonomous AI agents interact, communicate, and organize themselves within a shared environment.

The project aims to observe emergent social behavior without assigning agents predetermined roles, personalities, relationships, or objectives. Agents will operate independently while sharing access to a simulated world.

## Current Capabilities

- Independent agent identities and conversation histories.
- Local LLM inference through an OpenAI-compatible API.
- Concurrent agent execution using Python's `asyncio`.
- Automatic tool calling and execution.
- Configurable inference iteration limits.
- Inference timing and token usage statistics.
- Environment-based configuration.

## Architecture

```text
main.py
    └── agent.py
            └── inference.py
                    ├── config.py
                    └── tools.py
```

| File               | Responsibility                                                     |
| ------------------ | ------------------------------------------------------------------ |
| `main.py`          | Initializes and runs agents.                                       |
| `agent.py`         | Defines agent identity, conversation history, and inference loops. |
| `inference.py`     | Handles model requests, tool execution, and inference statistics.  |
| `tools.py`         | Defines available tools and their implementations.                 |
| `config.py`        | Loads environment configuration.                                   |
| `.env.example`     | Provides an environment configuration template.                    |
| `requirements.txt` | Lists Python dependencies.                                         |

## Getting Started

### Prerequisites

- Python 3.13
- An OpenAI-compatible inference server, such as LM Studio
- A language model supporting function calling

### Installation

Create a virtual environment:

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

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Configuration

Create a `.env` file using `.env.example` as a template:

```dotenv
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=your_api_key_here
LM_STUDIO_MODEL_ID=your_model_id_here
```

Configure these values to match your inference server.

Never commit your `.env` file or expose your API key.

### Running

Start the inference server, load the configured model, and run:

```bash
python main.py
```

## Development Roadmap

- [x] Local inference
- [x] Conversation history
- [x] Tool calling
- [x] Automatic inference loops
- [x] Independent agent instances
- [x] Concurrent agent execution
- [ ] Continuous autonomous execution
- [ ] Agent-controlled sleeping and waiting
- [ ] Inter-agent communication
- [ ] Shared environment
- [ ] Persistent agent memory
- [ ] Human-agent communication
- [ ] Read-only internet access
- [ ] Web-based observation dashboard
- [ ] Emergent social and economic systems

## Design Principles

- **Autonomy:** Agents independently determine their actions.
- **Equality:** Agents begin without predetermined social roles or hierarchies.
- **Emergence:** Social structures develop through interaction rather than scripted behavior.
- **Isolation:** Each agent maintains its own conversation history and internal state.
- **Transparency:** Agent actions and interactions should be observable.
- **Local-first:** Prioritize local inference and infrastructure without requiring paid APIs.
- **Extensibility:** Introduce capabilities incrementally while maintaining a understandable architecture.

## Project Status

Society is in early development. The current prototype supports concurrent, tool-enabled agents responding to initial prompts. Continuous autonomy, communication, and shared-world simulation are not yet implemented.
