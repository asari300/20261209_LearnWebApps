# LearnWebApps

Teaching material for learning web application frameworks and the fields around them (security, UI/UX, protocols, infrastructure, LLMs). Every framework builds the same "glossary wiki" app against one shared contract, and each chapter adds a write-up, small exercises and Anki cards.

The documents are written in Japanese. Start with [doc/plan/README.md](doc/plan/README.md) (policy and per-chapter plans). Working rules for agents are in [CLAUDE.md](CLAUDE.md).

Tools are pinned with [mise](https://mise.jdx.dev/) (`mise.toml`, `mise.lock`) and Python is managed with [uv](https://docs.astral.sh/uv/). To check a fresh checkout: `mise trust && mise install --locked && mise run check`.
