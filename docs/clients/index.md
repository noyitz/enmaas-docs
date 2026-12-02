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

## Choose a model and leave room for output

| Hosted model ID (case-sensitive) | Input |
| --- | --- |
| `rits/zai-org/glm-5-3` | Text only |
| `rits/deepseek-ai/DeepSeek-V4.1-Flash-1017` | Text and images |
| `rits/meta-models/Muse-Spark-Open-816B-A42B-NVFP4` | Text and images |

The supplied hosted service profile has a **1,048,576-token total context limit**. Input, history, tools, reasoning, and visible output compete for that budget. In particular, DeepSeek and Muse Spark need output headroom for reasoning. Client output ceilings in the downloads are configuration choices, not promised output sizes or additional context. GLM must not receive images, including images in resumed history.

Catalog visibility is advisory: an explicit model ID helps selection but does not grant authorization. Confirm your key's access and your deployment's backend configuration in [models](../use/models.md). Self-hosting does not automatically make these models available. Prices and budgets depend on the deployment; client catalog estimates are not a bill or a promise of free usage.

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
