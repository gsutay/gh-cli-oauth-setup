# Repository layout

| Path | Purpose / files |
|---|---|
| README.md | Overview, downloads, highlights; links for users and maintainers |
| AGENTS.md, CLAUDE.md, llms.txt | Context and rules for AI coding agents |
| VERSION, CHANGELOG.md | Package version and release history |
| CONTRIBUTING.md, SECURITY.md, LICENSE | Contribution guide, vulnerability reporting, MIT license |
| .github/ | CI (3 OSes), release workflow, Dependabot, issue and PR templates |
| docs/Linux/, docs/Mac/, docs/Windows/ | QUICK_START.md, OS manual, rollback and login-pause guidance |
| docs/shared/ | Troubleshooting, engineering design, security boundaries, validation status, acceptance checklist, flow SVG |
| docs/development/ | Layout, build and test, releasing |
| docs/dev/STATUS.md | Current state, decisions and gotchas for maintainers and agents |
| docs/using-with-ai.md | How to explore and adapt the repository with an AI agent |
| src/shared/setup.py | The one authentication, validation and logging engine |
| src/posix/ | Shared Bash bootstrap, configure and verify launchers |
| src/Linux/ | Linux installer and login diagnostic entry point |
| src/Mac/ | macOS installer |
| src/Windows/ | PowerShell installer, configure and verify entry points, and bootstrap |
| packaging/templates/ | Per-OS package README templates; placeholders replaced at build time |
| packaging/style.css | Style for the generated offline HTML docs |
| scripts/ | build.py and check.py |
| tests/ | Engine regression suite and mocked launcher smoke test |
| requirements-build.txt | Pinned documentation-build dependency; not a runtime dependency |
| build/ | Generated standalone Linux, Mac and Windows folders; gitignored |
| dist/ | Generated release ZIPs, checksums and metadata; gitignored, published by the release workflow |

Shared code lives in one place. Each release package gets its own copy, so users need only one OS
asset. Download links point at release assets, not committed ZIPs. Credentials, logs and
configuration backups never belong in Git.
