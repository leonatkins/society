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

## Phase 1 — Reliable continuous autonomy (core implemented; reliability follow-ups remain)

- [x] Validate tool argument JSON, argument types, registered tool names, and function signatures.
- [x] Handle retryable inference failures with SDK retries, a consecutive failure limit, and a recovery delay.
- [x] Separate bounded inference sessions from the continuous agent lifecycle, with explicit completion, failure, limit, and waiting outcomes.
- [x] Run agents continuously with fixed delays between sessions.
- [x] Configure request timeouts and retry/recovery limits through environment variables.
- [x] Add mocked agent tests covering recovery, limits, concurrency, cancellation, and continuous execution.
- [x] Add automated tests for tool execution and argument validation.
- [ ] Define handling for exceptions raised inside registered tool implementations.
- [x] Introduce agent-controlled sleeping and waiting without busy loops.
- [x] Handle normal operator interruption with a clean shutdown message.
- [ ] Complete agent failure isolation and graceful shutdown handling.
- [x] Add per-agent terminal logging, debug file logging, and color configuration.
- [ ] Attribute remaining raw inference logs to individual agents and make remaining execution limits configurable.

**Exit criteria:** Multiple agents can repeatedly act, wait, recover from isolated failures, and shut down cleanly without requiring repeated human prompts.

## Phase 2 — Inter-agent communication (working prototype; in progress)

- [x] Expand the simulation to four independently identified agents.
- [x] Provide the roster of other agents when the society starts.
- [x] Introduce per-agent tool registries and generate schemas from function annotations.
- [x] Provide a messaging tool with a bound sender identity, recipient and content validation, and immutable message records.
- [x] Implement FIFO per-agent inboxes and independent message delivery.
- [x] Translate incoming messages into model-readable events with sender provenance.
- [x] Make successful communication visible in color-coded terminal logs and plain-text file logs.
- [x] Test messaging schemas, sender spoofing rejection, invalid arguments, inbox isolation, delivery order, logging and the mocked inference-to-inbox pipeline.
- [x] Observe four agents initiate and respond to messages in a live simulation without repeated human mediation.
- [ ] Decide whether and how incoming messages interrupt an agent's waiting period; implement and test the chosen behavior.
- [ ] Define message handling during an active inference session, and test concurrent messaging behavior as the lifecycle evolves.

**Exit criteria:** Four agents can initiate and respond to conversations without repeated human mediation, with observable delivery and defined wake-up behavior. The current prototype demonstrates communication, but it does not yet provide a physical environment or immediate wake-ups.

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

## Deferred ideas — Observation and optional external access (not committed scope)

- [ ] Build a local web dashboard for agent activity, messages, world state, and requests.
- [ ] Display inference costs, latency, and resource usage.
- [ ] Add searchable event history and simulation controls.
- [ ] Explore optional read-only internet access with explicit permissions, limits, and isolation from host resources.
- [ ] Test long-running simulations and document observed behavior.

These ideas are not an active development phase. Revisit them only if Leon chooses to prioritize them.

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

The four-agent communication prototype is working. The terminal and log file show message sender and recipient, and the automated tests cover tool registration, delivery, provenance, and logging. A live run showed spontaneous coordination, but also repetitive conversation and claims about imaginary physical actions; no shared physical world exists yet.

**Recommended next decision:** How should messages wake waiting agents? Discuss timing, cancellation, and delivery semantics before implementing the chosen approach. After this and the remaining lifecycle reliability work, plan the minimal authoritative world state together. Leon owns these decisions; AI may implement and test the approved milestones.
