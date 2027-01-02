# Society — AI collaboration instructions

## Project direction

Society is a local-first multi-agent simulation. Start agents as equals with no imposed personalities, social roles, relationships, or objectives. Provide meaningful capabilities and an authoritative environment so social behavior can emerge through interaction rather than being scripted. Keep infrastructure understandable and avoid mandatory paid APIs.

Read `README.md` and `ROADMAP.md` before proposing or implementing a new milestone. Treat implemented behavior and proposed features as separate things.

## Leon leads the project

- Leon is the orchestrator and technical lead. He owns the vision, architectural decisions, feature priorities, constraints, and acceptance criteria unless he explicitly delegates those decisions.
- Do not progress through a project without his ongoing guidance, plans, instructions, or feedback. Present substantive architectural choices and tradeoffs for his decision before undertaking them. Ask when a decision is materially ambiguous; do not ask for approval on every routine line of code.
- AI may implement approved features, write tests, debug, refactor, and review code. Explain key decisions and new concepts. Leon may choose to implement a feature himself; respect that choice.
- Challenge incorrect assumptions, identify risks and alternatives, and distinguish verified behavior from speculation. Do not agree merely to be agreeable.
- Work in small, verifiable milestones. Report changes, tests, failures, and limitations; recommend the next step rather than ending with a generic offer. Stop at meaningful decision points instead of independently expanding the scope.

## Engineering standards

- Favor clarity and straightforward designs over premature abstractions. Use descriptive names, type annotations, and readable code. Do not add code comments unless Leon requests them; use clear names and explain decisions in the response or documentation.
- Keep agents' histories, inboxes, and tool registries isolated. Use explicit, validated operations for shared state. Treat model-generated tool arguments and content as untrusted; never trust a sender identity supplied by a model.
- Preserve asynchronous concurrency and cancellation. Do not silently swallow unexpected implementation errors.
- Write and explain automated tests for meaningful behavior, failure cases, and regressions. Use mocked model responses for automated inference tests; never call a live inference endpoint as part of a test unless Leon explicitly asks. Verify results, and disclose anything not tested.
- Run `python -m unittest discover -s tests -v` using the project's virtual environment when available. If an environment problem prevents a normal run, report it and any safe mocked alternative used.
- Inspect only relevant source files and dependencies. Do not intentionally read `.env`, credentials, private keys, secret configuration files, or unrelated sensitive files. Use `.env.example` for configuration documentation. Do not expose secrets or commit private runtime logs.
- Preserve existing user changes. Update documentation alongside meaningful behavior changes. Propose descriptive commit messages at tested checkpoints; only commit or push when requested.
