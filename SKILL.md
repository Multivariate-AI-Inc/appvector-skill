---
name: appvector-api
description: Look up AppVector ASO API contracts, refresh the production OpenAPI schema, or make authorized AppVector production requests. Use for AppVector; use the SearchVector skill for SearchVector SEO API tasks.
---

# AppVector API

The helper targets `https://appvector.io` only. Use only [production Redoc](https://appvector.io/api/redoc/) for API documentation. `python3 scripts/av_api.py update-docs` loads that page and follows its schema URL on the production host into `references/production-openapi.json`. The bundled schema was retrieved from that page on 2026-12-15 and may become stale. If refresh fails, report the limitation; do not invent a contract. `update-docs --dry-run` previews path counts without saving, and `validate` checks the cached schema structure. The cache does not update automatically.

Use `python3 scripts/av_api.py search "review insights"` to locate an operation and `python3 scripts/av_api.py show <operation-id>` to inspect its contract and referenced schemas. Run the helper using its absolute path when outside the skill folder.

Before an authenticated task, run `python3 scripts/av_api.py auth-status`. If credentials are missing, initiate `python3 scripts/av_api.py setup --launch` when a desktop terminal is available. Ask the user to enter their production token only in that terminal’s hidden prompt, never in chat or an agent terminal. After the user finishes, check auth-status again; launch alone does not complete setup. If launch is unavailable, show the reported manual command for the agent’s machine. Do not assume an unverified token-page URL.

The helper reads `MY_AV_TOKEN` from the environment, then the current workspace’s .env, then the saved production token. Add `--env-file` before the subcommand to select another .env file. The saved token is unencrypted in `~/.config/appvector/credentials.json` (or under `$XDG_CONFIG_HOME`), with owner-only permissions. Auth-status checks local configuration, not API access. Tokens are sent as `Authorization: Token` and must stay out of arguments, transcripts, and artifacts.

Use reads for inspection. Check whether an operation starts work or uses credits, and run that operation only when requested. Follow pagination and use the appropriate public app identifier for app-scoped operations.
