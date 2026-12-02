# ChatGPT desktop on macOS

This is an **experimental recipe for a Codex-backed desktop surface** that reads `~/.codex/config.toml` and a local model catalog. The supplied snapshot calls it ChatGPT desktop but records no app build. It does not establish that ordinary ChatGPT chats support arbitrary EnMaaS endpoints. Confirm that your installed app exposes the Codex configuration surface before changing anything; otherwise use the [Codex CLI guide](codex.md).

The local CLI is 0.172.0; that version does not identify the desktop app's embedded runtime. No desktop launch, model request, or tool call was tested for this guide. The [official configuration reference](https://developers.openai.com/codex/config-reference/) explains provider and local-catalog fields, but does not by itself validate this recipe for your desktop build.

## Configure the Codex-backed surface

Quit the app completely with **Cmd-Q**. Back up `~/.codex/config.toml` and `~/.codex/models.json` if present. Merge [config.toml](../assets/configs/chatgpt-desktop/config.toml) into the former and save [models.json](../assets/configs/chatgpt-desktop/models.json) as the latter. This changes the top-level model/provider for any CLI sharing that configuration too. The provider setup is:

```toml
model = "rits/deepseek-ai/DeepSeek-V4.1-Flash-1017"
model_provider = "enmaas"

[model_providers.enmaas]
name = "EnMaaS"
base_url = "https://api.example.com/v1"
env_key = "ENMAAS_KEY"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
```

Change the example endpoint and add a **top-level** catalog path before the provider table, using your actual absolute file path:

```toml
model_catalog_json = "/absolute/path/to/.codex/models.json"
```

This uses `/v1/responses`; it is not a Chat Completions or Messages configuration. The catalog download contains only the three approved hosted models. It preserves version-sensitive fields from the supplied snapshot, including `tool_mode`, `shell_type`, and `use_responses_lite`. JSON syntax validation cannot establish compatibility with the app's catalog schema. If the app rejects the file, restore your backup and use the CLI rather than guessing schema fields.

## Make the key available and smoke test

GUI apps launched by macOS may not inherit terminal exports. With the app still fully quit, load the user key using the [protected environment setup](index.md#prepare-the-endpoint-and-credential), then make it available to the user launch environment:

```bash
: "${ENMAAS_KEY:?Load your user key}"
/bin/launchctl setenv ENMAAS_KEY "$ENMAAS_KEY"
```

This keeps the key out of the catalog, settings, and a LaunchAgent plist. It is a login-session environment setting, not a persistent secret store; other processes in that user session may inherit it. For persistence, use your approved secret-manager/login integration instead of embedding a key in a plist. Do not print the value to verify it.

Reopen the app. In its Codex-backed surface, start a new session and choose DeepSeek V4.1 Flash (EnMaaS). Ask `Reply with exactly: OK`. Confirm the gateway/provider selection using that surface's available diagnostics. If it cannot expose or use this configuration, stop and roll back; an answer from the normal ChatGPT model is not an EnMaaS smoke test. Test tool execution only in a disposable project after a text response works.

GLM is text-only and has the [Responses limitations](codex.md#hosted-model-compatibility-and-optional-catalog-workaround) from the supplied snapshot. Keep the first test text-only even with DeepSeek or Muse Spark. Catalog capabilities do not prove end-to-end image, tool, or compaction support.

## Restart and rotate

Cmd-Q the app, load the rotated `ENMAAS_KEY`, run `launchctl setenv` again, and reopen into a fresh session. Updating a terminal alone does not update the GUI process. If a separate app-server owns the session, restart it through the app's documented controls too. Confirm the new key before revoking the old one.

## Roll back

Quit the app, restore both saved files (or remove only files newly created for this recipe), and clear the session variable:

```bash
/bin/launchctl unsetenv ENMAAS_KEY
```

Restore a prior session variable through protected storage if one existed, then reopen. Restore any CLI configuration affected by the shared files. See [key handling](../use/keys.md) and [troubleshooting](../operate/troubleshooting.md).
