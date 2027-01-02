# Society

Society is an experimental, local-first multi-agent simulation exploring how autonomous AI agents interact, communicate, and organize themselves in a shared environment.

The long-term goal is to observe emergent social behavior without assigning agents predetermined social roles, personalities, relationships, or objectives. Instead of scripting a society, the project aims to give agents the tools and environment needed to develop one themselves.

## Project Status

Society is currently in **Phase 2: Inter-agent communication**, with an implemented four-agent prototype and remaining lifecycle reliability work. Jupiter, Saturn, Mars, and Neptune run concurrently against an OpenAI-compatible inference server. They can discover one another through their initial roster, exchange private messages, send group messages and broadcasts, check the host's local time, and choose to wait.

| Capability | Status |
| --- | --- |
| Independent identities, conversation histories, and per-agent tool registries | Implemented |
| Concurrent, continuous inference and retryable error recovery | Implemented |
| Tool schema generation, argument validation, and inference statistics | Implemented |
| Agent-controlled waiting and incoming-message wake-ups | Implemented |
| Configurable per-agent inference pacing | Implemented |
| Agent discovery, inboxes, private/group messaging, and broadcasting | Implemented |
| Sender and recipient logging in the terminal and log file | Implemented |
| Shared world state and physical actions | Planned |
| Persistent memory and human-agent communication | Planned |

A live four-agent run demonstrated independent communication and spontaneous coordination. After the interruptible-wait milestone, Leon also observed live wait-interruption messages and color-coded private communication in the terminal. Live group/broadcast behavior and configured request pacing still need explicit verification. Their descriptions of exploration or physical actions are not evidence of actual simulated actions: there is no authoritative physical world yet. Conversation histories and inboxes exist only in memory and are lost on restart.

See the [development roadmap](ROADMAP.md) for completed milestones and proposed next steps. See [AGENTS.md](AGENTS.md) for the development workflow.

See [DEVELOPMENT.md](DEVELOPMENT.md) for the macOS and Windows setups, cross-device Git synchronization, separate stable runtime checkout, and the recommended model workflow in Codex, the primary development workspace after the handoff. Leon leads design and reviews each milestone; AI implements and tests approved changes.

## Architecture

```mermaid
flowchart TD
    M[main.py] --> S[Society registry]
    S --> J[Jupiter]
    S --> SA[Saturn]
    S --> MA[Mars]
    S --> N[Neptune]
    J --> I[Inference and tool execution]
    SA --> I
    MA --> I
    N --> I
    I --> L[OpenAI-compatible inference server]
    I --> T[Agent-specific messaging tools]
    T --> D[Society message delivery]
    D --> Q[Recipient inbox]
    Q --> R[Recipient conversation history]
    D --> G[Terminal and file logging]
```

| File | Responsibility |
| --- | --- |
| `main.py` | Registers four agents and their colors, configures logging, and starts Society. |
| `society.py` | Manages the agent registry, initial roster, concurrent execution, and message delivery. |
| `agent.py` | Maintains identities, conversation histories, inboxes, per-agent tools, inference sessions, and lifecycle delays. |
| `messages.py` | Defines immutable agent-to-agent message records. |
| `inference.py` | Calls the model asynchronously, records assistant and tool messages, and reports inference statistics. |
| `tools.py` | Generates function schemas, validates tool arguments and dispatches calls; provides time and wait tools. |
| `logging_utils.py` | Formats messages with sender and recipient names, optionally using Rich colors. |
| `config.py` | Loads and validates environment configuration. |
| `tests/` | Contains unit and mocked integration tests. |
| `.env.example` | Provides an environment configuration template. |
| `requirements.txt` | Lists pinned Python dependencies. |

### Agent lifecycle

Society supplies each agent with the names of the other agents and a startup message, then runs their independent loops with `asyncio.gather`. Before each inference request, an agent drains its inbox into its conversation history. Messages arriving during an active model request are queued until the next request boundary. Inference continues until one of four outcomes occurs:

| Outcome | Meaning |
| --- | --- |
| `COMPLETED` | The model returns a response without tool calls. |
| `LIMIT` | The session reaches its limit of 10 successful inference calls while the model is still requesting tools. |
| `FAILED` | The configured consecutive retryable inference failure limit is reached. |
| `WAITING` | A successful wait tool requests a pause; multiple wait calls use the largest valid duration. |

After a completed or limited session, the agent waits for up to one second. After a failed session, it waits five seconds. Explicit waits and normal idle delays end early when an incoming message arrives. The agent awaits its inbox with a timeout rather than polling, starting a second inference loop, or cancelling an active model request. Explicitly interrupted waits produce a `wait_interrupted` event containing the requested and elapsed durations and the reason. Retry and recovery delays are not interrupted by messages.

`MIN_INFERENCE_INTERVAL` sets the minimum start-to-start spacing between application-level inference requests for each agent independently, including tool follow-ups and agent-level retries. It defaults to zero. A wake-up makes the agent eligible to resume, but does not bypass the pacing interval. Time spent in inference, waiting, or recovery counts toward the interval. SDK-internal retry attempts are managed separately. This is real-time pacing, not simulated world time.

Unexpected implementation errors propagate rather than being silently swallowed; full failure isolation is not yet implemented.

Asynchronous execution allows another agent to make progress while one awaits inference, sleeps, or recovers from a retryable failure. Actual simultaneous model processing depends on the inference server and hardware.

### Tools and communication

| Tool | Parameters exposed to the model | Effect |
| --- | --- | --- |
| `get_current_time` | None | Returns the host's local date and time. |
| `wait` | `seconds` | Requests an asynchronous pause of up to a positive finite duration. Incoming messages interrupt it. |
| `send_message` | `recipients` (array of agent names), `content` | Queues a private message for one recipient or a group message for several. |
| `broadcast_message` | `content` | Queues a message for every registered agent except the sender. |

Each agent has its own registry and schemas. Society binds the sender identity to both messaging functions when registering that agent, so the model cannot supply or override the sender argument. All recipients are validated before any delivery; empty, unknown, duplicate, non-string, and self-addressed recipients are rejected. Each recipient receives the same immutable `AgentMessage`, including the full recipient tuple, in their independent FIFO queue. Group audiences are selected per message; persistent named groups are not implemented.

The agent translates incoming messages into user-role JSON events containing `sender`, `recipients`, `content`, `is_broadcast`, and the event type. The user role is a transport convention, not an assertion that the message comes from a human. Successful delivery means queued, not read or acknowledged. Each group send or broadcast generates one log record; the terminal labels broadcasts as Everyone, while the file records the full broadcast audience.

Example tool arguments for private messaging, group messaging, and broadcasting, respectively:

```jsonl
{"recipients": ["Saturn"], "content": "Hello!"}
{"recipients": ["Saturn", "Mars"], "content": "Let's meet."}
{"content": "Hello, everyone!"}
```

Function schemas can be generated from supported scalar type annotations, lists of supported scalars, and `Annotated` parameter descriptions. Runtime validation still checks malformed JSON, non-object arguments, unknown tools, incorrect signatures, and tool-specific invalid values.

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
| `MIN_INFERENCE_INTERVAL` | `0.0` | Minimum seconds between consecutive inference-request starts for each agent. Set to e.g. `5.0` to slow the simulation. Must be finite and non-negative. |

The SDK-level retry configuration is separate from agent-level recovery. Successful inference calls reset the agent's consecutive failure counter.

Never commit your `.env` file or expose API keys.

### Running the simulation

Start the inference server, load the configured model, and run:

```bash
python main.py
```

The four agents run until interrupted. The terminal shows color-coded agent responses, successful sender-to-recipient message delivery, waits, and warnings at `INFO` level or above. `society.log` records plain-text logs at `DEBUG` level or above, including raw assistant responses and inference statistics when available. The log can contain conversation content and should remain private. Press `Ctrl+C` to stop the process.

Example terminal message (illustrative):

```text
00:12:20 INFO     Neptune → Jupiter: What's your status?
```

### Running tests

After installing dependencies and setting the configuration variables above, run:

```bash
python -m unittest discover -s tests -v
```

The tests mock inference responses and do not require a running model server. At the interruptible-wait/group-messaging milestone (commit `ffdc7a4`), all 86 tests passed with the SDK constructor mocked in the attached execution environment. The ordinary test run in that environment was blocked during SDK import by a missing SOCKS proxy dependency (`socksio`); this was not a live inference test. They cover the agent lifecycle, tool validation and schemas, registration and isolation, message provenance and FIFO delivery, group and broadcast delivery, logging formats, interruptible waits, per-agent pacing, configuration validation, and the agent messaging pipeline through mocked model responses. Tests can also be discovered through the VS Code Testing view.

## Design Principles

- **Autonomy:** Agents independently determine their actions within the capabilities provided to them.
- **Equality:** Agents begin without predetermined social roles or hierarchies.
- **Emergence:** Social structures develop through interaction rather than scripted behavior.
- **Isolation:** Each agent maintains its own conversation history and state.
- **Transparency:** Agent actions and interactions should be observable.
- **Local-first:** Prioritize local inference and infrastructure without requiring paid APIs.
- **Extensibility:** Introduce capabilities incrementally while maintaining an understandable architecture.
