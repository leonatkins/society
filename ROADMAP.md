# Society — Development Roadmap

## Vision

Build a local-first, observable society of autonomous AI agents sharing a simulated environment. Begin with four equal agents without predetermined roles, personalities, relationships, or objectives. Allow social structures and economic behavior to emerge through interaction rather than scripting them.

This roadmap is a proposed development sequence, not a fixed deadline or a claim that planned features already work.

## Phase 0 — Inference foundation (implemented prototype)

- [x] OpenAI-compatible local inference
- [x] Independent agent identities and conversation histories
- [x] Tool calling and execution
- [x] Bounded inference loops
- [x] Concurrent agent execution with asyncio
- [x] Environment configuration and inference statistics
- [x] README and dependency requirements

## Phase 1 — Reliable continuous autonomy (next)

- [ ] Handle malformed tool arguments, unknown tools, and tool execution errors.
- [ ] Handle inference failures with bounded retries and backoff.
- [ ] Isolate agent failures and support graceful shutdown.
- [ ] Separate a bounded inference turn from the continuous agent lifecycle.
- [ ] Introduce agent-controlled sleeping and waiting without busy loops.
- [ ] Attribute logs to individual agents and configure execution limits.
- [ ] Add automated tests using mocked inference.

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
- [ ] Introduce configurable needs and resource constraints.

**Exit criteria:** Agents can observe and change the same environment through validated actions without corrupting shared state.

## Phase 4 — Persistent memory and state

- [ ] Persist agent identities, world state, and relevant event history.
- [ ] Bound conversation context growth.
- [ ] Introduce agent-specific memory storage and retrieval.
- [ ] Support save, restart, and recovery.
- [ ] Test persistence and isolation.

**Exit criteria:** A simulation can restart while preserving its authoritative state and relevant agent memories.

## Phase 5 — Human interaction and governance

- [ ] Provide human-to-agent communication.
- [ ] Define structured requests for new capabilities, resources, or rule changes.
- [ ] Allow the human operator to approve, reject, or attach conditions to requests.
- [ ] Enforce decisions in the simulation rather than relying on prompt compliance.
- [ ] Record requests, decisions, and resulting actions.

**Exit criteria:** Agents can formally petition the operator, and approved or rejected requests have enforceable, auditable outcomes.

## Phase 6 — Economy and emergent society

- [ ] Introduce money, ownership, expenses, and resource scarcity.
- [ ] Support validated transfers, exchanges, and earning opportunities.
- [ ] Enable cooperation and interdependent services without assigning fixed occupations.
- [ ] Track economic invariants and prevent unauthorized resource creation.
- [ ] Observe emergent relationships, roles, norms, and institutions.

**Exit criteria:** Agents can independently organize exchanges and cooperation within consistent economic rules.

## Phase 7 — Observation and optional external access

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

Phase 1: make the existing inference prototype reliable, then introduce continuous execution and waiting. Do not expand the world or economy until the agent lifecycle is stable.
