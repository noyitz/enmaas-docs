# Claude Code

Claude Code connects through EnMaaS's **Anthropic Messages** endpoint. It is designed for Anthropic models; using the hosted open-weight models is a compatibility recipe, not Anthropic-supported non-Claude model use. See the [official gateway guide](https://code.claude.com/docs/en/llm-gateway).

## Configure

Follow the [shared credential setup](index.md#prepare-the-endpoint-and-credential). Back up `~/.claude/settings.json`, then merge [settings.json](../assets/configs/claude-code/settings.json) into it. A minimal configuration is:

```json
{
  "model": "rits/zai-org/glm-5-3",
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.example.com",
    "CLAUDE_CODE_USE_VERTEX": "",
    "ANTHROPIC_VERTEX_PROJECT_ID": "",
    "CLOUD_ML_REGION": ""
  }
}
```

Use the origin with **no `/v1` suffix**: Claude Code appends `/v1/messages`. Supply the user key through the environment rather than JSON:

```bash
: "${ENMAAS_KEY:?Load your user key}"
export ANTHROPIC_API_KEY="$ENMAAS_KEY"
```

Remove conflicting direct-provider variables from your EnMaaS launch environment and settings, including active Vertex, Bedrock, or Foundry routing switches and stale `ANTHROPIC_DEFAULT_*` model mappings. The empty Vertex values above cancel those particular inherited settings; they are not a replacement for checking other provider configuration. Avoid mixing an old `ANTHROPIC_AUTH_TOKEN` or OAuth token with this API-key recipe. Preserve your previous environment for rollback.

## Launch and smoke test

```bash
claude --version
claude --model 'rits/zai-org/glm-5-3'
```

Accept the prompt to use your environment API key if shown. Run `/status` to confirm the gateway base URL and credential source, then ask `Reply with exactly: OK`. Use `/model` or a fresh launch with the exact DeepSeek or Muse Spark ID from the [client index](index.md#choose-a-model-and-leave-room-for-output) to test another model. A catalog entry or picker option does not grant model access.

If the key was previously rejected, exit before changing stored approval state, since Claude Code can rewrite it on close. Prefer the client's documented credential controls for your installed version. Do not remove unrelated login state to repair an EnMaaS model-selection issue.

## Optional settings depend on the version

The supplied snapshot identifies **2.1.242+** for `modelPicker.options`, with a required top-level `model`. It also discusses **2.1.300** classifier timeouts and **2.1.305** Vertex boolean handling. These historical observations do not verify every intervening or newer release. The minimal download deliberately omits picker metadata, gateway-discovery flags, effort overrides, and automatic-mode workarounds.

For a build that documents the picker schema, an optional complete JSON fragment to merge is:

```json
{
  "model": "rits/zai-org/glm-5-3",
  "modelPicker": {
    "options": [{
      "model": "rits/zai-org/glm-5-3",
      "label": "GLM 5.3",
      "description": "Hosted via EnMaaS",
      "behavesAs": "claude-opus-4-8"
    }]
  }
}
```

`behavesAs` is a client compatibility hint copied from that version-scoped recipe, not the actual serving model. Check support before adding it. Keep effort at its native default unless the installed client documents an override. Some versions estimate unfamiliar models at a smaller context window; do not assume that adding picker metadata changes the server limit.

Background requests, subagents, and automatic-mode safety checks can use different model tiers. A successful main-model reply does not confirm those calls are authorized. The supplied snapshot reports GLM reasoning delays causing classifier timeouts in 2.1.300. Test those workflows separately; do not disable safety checks as a connection fix. GLM is text-only, and DeepSeek/Muse Spark need reasoning headroom. See [limits](../use/limits.md).

## Restart and rotate

Exit Claude Code, reload the protected `ENMAAS_KEY`, reassign `ANTHROPIC_API_KEY`, and start a new process. Updating `ENMAAS_KEY` alone does not update a previously exported alias. Restart any extension or desktop parent process that supplies the environment.

## Roll back

Exit, restore the saved settings file, unset the EnMaaS `ANTHROPIC_API_KEY` alias and gateway environment overrides, and restore the prior provider environment. Relaunch using your previous command. See [troubleshooting](../operate/troubleshooting.md).
