# Using this repository with an AI coding agent

This project was built with an AI coding agent as a pair programmer, and its documentation is
written so your agent can get full context quickly.

## What your agent should read

| File | Why |
|---|---|
| [AGENTS.md](../AGENTS.md) | Commands, layout, conventions and credential-safety invariants. `CLAUDE.md` points here too. |
| [docs/dev/STATUS.md](dev/STATUS.md) | Current state, decisions with reasons, gotchas |
| [docs/shared/technical-notes.md](shared/technical-notes.md) | Engineering design of the engine |
| [docs/shared/security-boundaries.md](shared/security-boundaries.md) | What the package does and does not guarantee |
| [llms.txt](../llms.txt) | Index of every document |

## Ground rules

- **Let the agent read, test and edit. Don't let it run the installers.** They install software,
  change global configuration and start a real sign-in. The unit tests mock all of that.
- **Never paste tokens, device codes, `backups/` files or unredacted logs into a chat.**
- Ask the agent to run the unit tests and `scripts/check.py` before proposing a change.

## Prompts that work well

Understand it:

> Read AGENTS.md, docs/shared/technical-notes.md and docs/shared/security-boundaries.md. Explain
> how the package proves a developer is using expiring OAuth in the keyring without ever reading
> the token, and what it can't guarantee.

Adapt it:

> Add support for openSUSE (zypper) to the Linux installer. Follow AGENTS.md: pin the GitHub CLI
> signing key by SHA-256, add unit tests with mocked commands, update docs/Linux/linux.md and the
> validation status, and run the tests and package checks.

> Our developers sign in through SAML SSO. Add an "Organization SSO" section to the troubleshooting
> guide with the steps users see, without changing the engine.

Review it:

> Act as a security reviewer. Read src/shared/setup.py and the launchers. Look for any path where
> token material, a device code or a credential helper value could reach a log, the terminal, or
> disk. Cite file and line for each finding.

## How the docs are structured for agents

- **One source of truth per topic**, linked rather than repeated.
- **Invariants are explicit and tested.** Redaction, override refusal, helper-only probes and log
  retention each have regression tests with sentinel values, so an agent's mistake fails fast.
- **Decisions include their reasons**, so an agent doesn't "simplify" away something deliberate,
  such as refusing `GH_TOKEN` instead of unsetting it.
