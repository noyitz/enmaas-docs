# Connect a client

Use your **EnMaaS user API key**, issued for inference. Administrator tokens and upstream provider credentials do not belong in client configuration. Start with the [quickstart](../use/quickstart.md), then choose a guide.

| Client | Recipe scope | API used by this recipe |
| --- | --- | --- |
| [OpenCode](opencode.md) | OpenCode 2.x; v1 uses a different schema | Chat Completions |
| [Pi](pi.md) | Custom-provider models and command-backed authentication | Chat Completions |
| [Goose](goose.md) | Declarative custom provider | Chat Completions |
| [Codex CLI](codex.md) | Separate profile files from 0.169; local help checked at 0.172.0 | Responses |
| [Claude Code](claude-code.md) | Messages gateway; optional picker from 2.1.242 | Anthropic Messages |
| [ChatGPT desktop](chatgpt-desktop.md) | Experimental macOS Codex-backed surface; app build unrecorded | Responses |

These are configuration recipes adapted from a supplied client snapshot, not reports of live client tests. Pi and Goose versions were not pinned in that snapshot. Check the version/help of your installed client before adopting advanced settings. Downloads are public, contain no credential, and use example endpoints.

## Prepare the endpoint and credential

Replace `https://api.example.com` with the endpoint issued for your deployment. For a gateway using `https://gateway.example.com:8443`, retain port `8443` and the API path shown in the guide. Use trusted HTTPS certificates; do not bypass TLS validation.

Load `ENMAAS_KEY` from a secret manager or a private environment file before starting the client. For a shell-compatible file you maintain outside the repository:

```bash
chmod 600 "$HOME/.config/enmaas/client.env"
set -a
. "$HOME/.config/enmaas/client.env"
set +a
: "${ENMAAS_KEY:?Load an EnMaaS user key first}"
```

The file should define `ENMAAS_KEY`; enter the value through your secret-management workflow, not a command containing a literal key in shell history. Never commit it, paste it into JSON settings, or include it in troubleshooting output. These recipes use `ENMAAS_KEY` directly; Claude Code needs its own `ANTHROPIC_API_KEY` variable. `ENMAAS_API_KEY` is only a legacy alias and is not needed by these downloads. See [key handling and rotation](../use/keys.md).

## Check the API path

| Dialect | Base setting in these recipes | Request path |
| --- | --- | --- |
| Chat Completions | `https://api.example.com/v1` (Goose splits origin/path) | `/v1/chat/completions` |
| Responses | `https://api.example.com/v1` | `/v1/responses` |
| Anthropic Messages | `https://api.example.com` | `/v1/messages` |

Do not append the full operation path to an SDK base URL that already appends it. See the [API reference](../use/api.md) and [limits](../use/limits.md).

## Validate, rotate, or roll back

Back up each existing file before merging settings. Run the guide's smoke test in a disposable project with no sensitive files. An expected `OK` reply checks a basic request; tool calls, images, long history, and compaction need separate testing for your client version. These instructions have not been run against a live deployment.

After rotating a key, reload the protected environment and restart every client process or server that captured the old value. Confirm the new key works before revoking the old one. If setup fails, restore the saved files and environment, restart, and follow [troubleshooting](../operate/troubleshooting.md): 401 usually concerns credentials; 403 can concern authorization or budget; 404 can concern model/path; 400 can concern unsupported request content.
