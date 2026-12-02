# Codex CLI

Codex uses the OpenAI-compatible **Responses API**, not Chat Completions. This recipe targets the separate profile layout introduced in **0.169** in the supplied snapshot. Local checks on **2026-12-02** found `codex-cli 0.172.0`; `codex --help` confirms that `--profile enmaas` loads `$CODEX_HOME/enmaas.config.toml`. These were local help/catalog checks, not inference tests.

## Configure

Load `ENMAAS_KEY` using the [shared setup](index.md#prepare-the-endpoint-and-credential). Back up existing files first. Merge [config.toml](../assets/configs/codex/config.toml) into `~/.codex/config.toml`:

```toml
[model_providers.enmaas]
name = "EnMaaS"
base_url = "https://api.example.com/v1"
env_key = "ENMAAS_KEY"
wire_api = "responses"
```

Save [enmaas.config.toml](../assets/configs/codex/enmaas.config.toml) beside it:

```toml
model = "rits/deepseek-ai/DeepSeek-V4.1-Flash-1017"
model_provider = "enmaas"
```

Change the example endpoint in the provider block. The client appends `/responses` to `/v1`, producing `/v1/responses`. Keep both files together; a profile with a model but no provider definition is incomplete. Use the explicit hosted ID even if catalog discovery omits it. Muse Spark is another candidate from the [hosted model list](index.md#choose-a-model-and-leave-room-for-output); model access still depends on the deployment and your user key.

For versions before 0.169, the supplied recipe used `[profiles.enmaas]` inside `config.toml` instead of a separate file. Check the installed version's help before migrating. See the [official configuration reference](https://developers.openai.com/codex/config-reference/) for provider and catalog fields.

## Launch and smoke test

```bash
codex --version
: "${ENMAAS_KEY:?Load your user key}"
codex --profile enmaas
```

In a disposable project, confirm the selected provider/model, then ask `Reply with exactly: OK`. A noninteractive equivalent, from a Git working directory, is:

```bash
codex exec --profile enmaas 'Reply with exactly: OK'
```

Keep sessions text-focused initially. A reply alone does not establish tool, image, automatic approval review, or compaction compatibility. To try the setup without merging your normal configuration, set `CODEX_HOME` to a private directory containing **both** downloaded TOML files before launching.

## Hosted-model compatibility and optional catalog workaround

The supplied snapshot reports GLM failures for unsupported Responses item types, image history, and compaction; it also reports client context estimates smaller than the hosted limit. Start with DeepSeek or Muse Spark for Responses workflows, and independently test the tools you need. The hosted limit of 1,048,576 tokens does not guarantee that a client estimates or uses that entire window.

The snapshot contains a GLM catalog workaround exercised there with **0.162.1**, with generation rechecked there at **0.163.0**. It replaces grammar-based patch tools with direct tools, disables search, and redirects automatic approval review to the hosted model. This is a version-scoped workaround, not a generally verified fix. An automatic review may otherwise use a different model and fail that model's authorization or budget checks.

Local 0.172.0 help confirms `codex debug models --bundled`, and its bundled catalog still has the `gpt-5.5` template used below. No live request or automatic-review test was performed. Only try this if your installed version supports the command and catalog fields, and after backing up any existing generated catalog:

```bash
codex debug models --bundled | jq '
  [.models[] | select(.slug == "gpt-5.5")
    | .slug = "rits/zai-org/glm-5-3"
    | .display_name = "GLM 5.3 (EnMaaS)"
    | .auto_review_model_override = "rits/zai-org/glm-5-3"
    | .apply_patch_tool_type = null
    | .tool_mode = "direct"
    | .supports_search_tool = false
    | .input_modalities = ["text"]]
  | if length == 0 then error("catalog template absent")
    else {models: .} end' > "$HOME/.codex/enmaas-glm-models.json.tmp"   && mv "$HOME/.codex/enmaas-glm-models.json.tmp" "$HOME/.codex/enmaas-glm-models.json"
```

Add these top-level settings to `enmaas.config.toml`, using the absolute path to your generated file:

```toml
model = "rits/zai-org/glm-5-3"
model_provider = "enmaas"
model_catalog_json = "/absolute/path/to/enmaas-glm-models.json"
web_search = "disabled"
```

The [official reference](https://developers.openai.com/codex/config-reference/) documents `model_catalog_json` as a startup catalog path that a profile can override. Catalog internals are version-sensitive. If the template disappears, stop and inspect the new schema rather than assuming another model is a compatible template. The upstream [vLLM Responses work](https://github.com/vllm-project/vllm/pull/58613) referenced by the supplied recipe is background, not evidence that your backend has a fix.

## Restart, rotate, and roll back

After editing either file or loading a rotated key, exit Codex and start a fresh process/session; restart a shared app-server if it owns the session environment. Confirm the new key works before revoking the previous one. To roll back, exit, restore the saved config and profile, and relaunch using your prior command. Do not assume a profile named `default` exists. Remove the optional catalog settings and restore the prior generated file if you tried the workaround. See [troubleshooting](../operate/troubleshooting.md).
