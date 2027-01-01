# Society — Development Roadmap

## Vision

Build a local-first, observable society of autonomous AI agents sharing a simulated environment. Begin with four equal agents without predetermined roles, personalities, relationships, or objectives. Allow social structures to emerge through interaction rather than scripting them. No built-in economic system is planned.

This roadmap is a proposed development sequence, not a fixed deadline or a claim that planned features already work.

## Phase 0 — Inference foundation (implemented prototype)

- [x] OpenAI-compatible local inference
- [x] Independent agent identities and conversation histories
- [x] Tool calling and execution
- [x] Bounded inference loops
- [x] Concurrent agent execution with asyncio
- [x] Environment configuration and inference statistics
- [x] README and dependency requirements

## Phase 1 — Reliable continuous autonomy (in progress)

- [x] Validate tool argument JSON, argument types, registered tool names, and function signatures.
- [x] Handle retryable inference failures with SDK retries, a consecutive failure limit, and a recovery delay.
- [x] Separate bounded inference sessions from the continuous agent lifecycle, with explicit completion, failure, and limit outcomes.
- [x] Run agents continuously with fixed delays between sessions.
- [x] Configure request timeouts and retry/recovery limits through environment variables.
- [x] Add mocked agent tests covering recovery, limits, concurrency, cancellation, and continuous execution.
- [ ] Add automated tests for tool execution and argument validation.
- [ ] Define handling for exceptions raised inside registered tool implementations.
- [ ] Introduce agent-controlled sleeping and waiting without busy loops.
- [ ] Complete agent failure isolation and graceful shutdown handling.
- [ ] Attribute all inference logs to individual agents and make remaining execution limits configurable.

**Exit criteria:** Multiple agents can repeatedly act, wait, recover from isolated failures, and shut down cleanly without requiring repeated human prompts.

## Phase 2 — Inter-agent communication

- [ ] Expand the simulation to four independently identified agents.
- [ ] Provide tools to discover other agents and send messages.
- [ ] Implement per-agent inboxes and message delivery.
- [ ] Define how incoming messages wake waiting agents.
- [ ] Preserve message provenance and prevent impersonation.
- [ ] Test concurrent messaging and delivery behavior.

**Exit criteria:** Four agents can initiate and respond to conversations without human mediation, with observable message delivery.

## Phase 3 — Shared simulated environment

- [ ] Introduce authoritative world state separate from agent conversation history.
- [ ] Model a small shared household with locations, objects, and simulated time.
- [ ] Provide observation and movement tools.
- [ ] Validate actions against world rules and agent permissions.
- [ ] Resolve conflicting concurrent actions consistently.

**Exit criteria:** Agents can observe and change the same environment through validated actions without corrupting shared state.

## Phase 4 — Persistent memory and state

- [ ] Persist agent identities, world state, and relevant event history.
- [ ] Bound conversation context growth.
- [ ] Introduce agent-specific memory storage and retrieval.
- [ ] Support save, restart, and recovery.
- [ ] Test persistence and isolation.

**Exit criteria:** A simulation can restart while preserving its authoritative state and relevant agent memories.

## Phase 5 — Minimal human interaction

- [ ] Provide human-to-agent communication.
- [ ] Provide a simple channel for agents to request operator assistance or permission.
- [ ] Keep operator control minimal; do not implement a formal governance system or policy engine.

**Exit criteria:** The operator and agents can communicate without requiring an elaborate governance framework.

## Phase 6 — Observation and optional external access

- [ ] Build a local web dashboard for agent activity, messages, world state, and requests.
- [ ] Display inference costs, latency, and resource usage.
- [ ] Add searchable event history and simulation controls.
- [ ] Explore optional read-only internet access with explicit permissions, limits, and isolation from host resources.
- [ ] Test long-running simulations and document observed behavior.

**Exit criteria:** The operator can inspect and control the simulation without modifying source code; optional external access is constrained and auditable.

## Engineering principles

- Local-first; no mandatory paid APIs.
- Keep agents equal at initialization and avoid scripting desired social outcomes.
- Treat model output as untrusted; validate all state-changing actions.
- Keep host credentials, files, and unrestricted execution outside agent capabilities.
- Favor small, understandable implementations over premature abstractions.
- Add tests for meaningful behavior and failure cases.
- Commit tested milestones with descriptive messages.
- Update this roadmap when implementation decisions or priorities change.

## Current focus

Phase 1: the two-agent prototype now runs continuously with bounded inference sessions, retryable error recovery, and automated agent tests. The next focus is tool-execution testing and agent-controlled waiting, followed by completing lifecycle reliability. Do not expand the world until the agent lifecycle is stable.
