# AppVector for AI assistants

Ask Codex, Gemini CLI, Claude Code, or Cursor about your apps, keyword rankings, and reviews in plain language.

## Get started

**Copy this message into your assistant**

> Install the AppVector skill from https://github.com/Multivariate-AI-Inc/appvector-skill and connect my account. Then show me my tracked apps.

Use an assistant that can install skills and run commands on your computer. If you paste just the link and the assistant describes the project, say **“Install it and connect my account.”**

1. Sign in to [AppVector](https://appvector.io/users/get_token/) when your browser opens. Copy your API token, the private key that gives the assistant access to your account.
2. Paste it into the separate terminal window and press Enter. It's normal for nothing to appear as you paste. **Never paste your token into chat.**
3. Tell your assistant **“Done.”** It can now try to list your apps.

If you already connected AppVector, setup skips the sign-in step. On a remote computer or a device without a supported desktop, ask your assistant for the manual setup command. A chat window without local tools cannot install the skill on your computer.

## What to ask next

- “Which keywords lost the most positions last week?”
- “Summarize the most common complaints in my app's latest reviews.”
- “Update my AppVector skill.”
- “Refresh the AppVector API docs.”

## For assistants handling setup

When the user wants this repository installed, use your skill installer or the matching command below. Install for the current assistant only. These commands make the skill available across projects. Omit `-g` for a project installation.

| Assistant | Install | User-wide skill folder |
| --- | --- | --- |
| Codex | `npx skills add Multivariate-AI-Inc/appvector-skill -g -a codex` | `~/.agents/skills/appvector-api` |
| Gemini CLI | `npx skills add Multivariate-AI-Inc/appvector-skill -g -a gemini-cli` | `~/.gemini/skills/appvector-api` |
| Claude Code | `npx skills add Multivariate-AI-Inc/appvector-skill -g -a claude-code` | `~/.claude/skills/appvector-api` |
| Cursor | `npx skills add Multivariate-AI-Inc/appvector-skill -g -a cursor` | `~/.cursor/skills/appvector-api` |

For other [supported assistants](https://github.com/vercel-labs/skills/blob/main/docs/agents.md), use `npx skills add Multivariate-AI-Inc/appvector-skill` and choose the assistant. The Skills CLI requires Node.js 22.20 or later. The helper needs Python 3.9+ and uses the standard library. If Node is unavailable, use the assistant's native installer or copy the whole skill folder into its skills directory.

Installation alone does not start sign-in. Read the installed [SKILL.md](SKILL.md) and run the following from the installed folder for account setup.

```sh
python3 scripts/av_api.py connect
```

On macOS or desktop Linux this requests a separate terminal when needed. Follow the instructions in SKILL.md to finish setup. If the skill isn't discovered yet, use the installed helper directly and reload the assistant when needed.

## Updates and account settings

For a user-wide Skills CLI install, run `npx skills update appvector-api -g`. Use `-p` instead for a project install. For other installers, use their update process. Updates run on request.

The bundled reference comes from [AppVector Redoc](https://appvector.io/api/redoc/). To refresh only the reference, run `python3 scripts/av_api.py update-docs` from the installed folder. If offline, you can still search the bundled copy.

To replace a token, run `python3 scripts/av_api.py setup` in your own terminal from the installed folder. Add `--no-browser` to open the printed link yourself. Setup saves an unencrypted file at `~/.config/appvector/credentials.json` or under `$XDG_CONFIG_HOME`, with owner-only permissions on Unix. Deleting the file removes that local copy. It does not revoke the token. An existing `MY_AV_TOKEN` in the environment or selected workspace `.env` overrides the saved token.
