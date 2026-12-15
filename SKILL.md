---
name: appvector-api
description: Connect or update AppVector, list tracked apps, analyze store rankings, research keywords, inspect reviews, and work with the AppVector production ASO API. For SearchVector SEO requests use the SearchVector skill.
---

# AppVector API

The helper targets `https://appvector.io` only. Use only [production Redoc](https://appvector.io/api/redoc/) for API documentation. `python3 scripts/av_api.py update-docs` loads that page and follows its schema URL on the production host into `references/production-openapi.json`. The bundled schema was retrieved from that page on 2026-12-15 and may become stale. If refresh fails, report the limitation; do not invent a contract. `update-docs --dry-run` previews path counts without saving, and `validate` checks the cached schema structure. The cache does not update automatically.

Use `python3 scripts/av_api.py search "review insights"` to locate an operation and `python3 scripts/av_api.py show <operation-id>` to inspect its contract and referenced schemas. Run the helper using its absolute path when outside the skill folder.

For account setup or the first authenticated task, run `python3 scripts/av_api.py connect` using the installed helper's absolute path from the user's workspace. Skip connection for documentation questions. If setup launches, guide the user to sign in at https://appvector.io/users/get_token/ and paste the token only in the separate terminal's hidden prompt. Never collect it through chat or an agent terminal. If launch fails, provide the printed command for the user's own terminal on the same computer. After they finish, run `auth-status` and resume their request. A launch alone does not confirm setup. Don't repeat the launch while waiting.

For “update my AppVector skill”, use the original installer. For Skills CLI use `npx skills update appvector-api -g` for user-wide installs or `-p` for project installs. Confirm the installed path and run `validate` afterward. For a docs-only refresh use `update-docs`.

The helper reads `MY_AV_TOKEN` from the environment, then the current workspace’s .env, then the saved production token. Add `--env-file` before the subcommand to select another .env file. The saved token is unencrypted in `~/.config/appvector/credentials.json` (or under `$XDG_CONFIG_HOME`), with owner-only permissions. Auth-status checks local configuration, not API access. Tokens are sent as `Authorization: Token` and must stay out of arguments, transcripts, and artifacts.

Use reads for inspection. Check whether an operation starts work or uses credits, and run that operation only when requested. Follow pagination and use the appropriate public app identifier for app-scoped operations.
