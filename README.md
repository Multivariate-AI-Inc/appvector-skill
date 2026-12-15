# AppVector API skill

Inspect the AppVector production API schema and make authorized production requests. Python 3 is required.

## Installation

Place or link this folder in your agent's skills directory. If published as a repository compatible with the Skills CLI, install with `npx skills add <repository>`. Installation does not run credential setup.

## Credentials

The agent can run `python3 scripts/av_api.py auth-status` and launch `python3 scripts/av_api.py setup --launch` on a supported desktop. Enter your production token in the separate terminal's hidden prompt, never in chat. If launching is unavailable, run `python3 scripts/av_api.py setup` yourself on the agent's machine. Obtain the token through your normal AppVector production account process.

Setup saves the token as unencrypted JSON in `~/.config/appvector/credentials.json` (or `$XDG_CONFIG_HOME/appvector/credentials.json`), with owner-only directory and file permissions. Delete this file to remove the local token; this does not revoke it. `MY_AV_TOKEN` in the environment takes precedence, followed by the selected workspace `.env`, followed by the saved token. Pass `--env-file PATH` before the command to select a different environment file.

## API references

The sole API documentation source is https://appvector.io/api/redoc/. The helper loads its schema from the URL specified by that page on the production host. The bundled production schema was retrieved on 2026-12-15. Run `update-docs` to refresh it; if the endpoint is unavailable, the existing cache remains available but may be stale.

Run `python3 scripts/av_api.py update-docs --dry-run` to compare path counts without writing, `python3 scripts/av_api.py update-docs` to refresh the cached production schema, and `python3 scripts/av_api.py validate` to check its structure. Neither the skill nor its schema updates automatically. A successful local credential check does not verify API access.
