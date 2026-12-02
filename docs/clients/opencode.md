# OpenCode

This recipe targets **OpenCode 2.x**, which uses `providers` (plural). OpenCode v1 uses `provider` and a different runtime configuration; do not install this file into v1. Check `opencode --version` first. The [official configuration](https://opencode.ai/docs/config/) and [provider reference](https://opencode.ai/docs/providers/) describe the v2 schema and environment substitution.

## Configure

Follow the [shared endpoint and credential setup](index.md#prepare-the-endpoint-and-credential). Back up `~/.config/opencode/opencode.json` if it exists. Download [opencode.json](../assets/configs/opencode/opencode.json), change its example endpoint, and merge its `providers` and default `model` into that file. The minimal GLM setup is:

```json
{
  "model": "zai/glm-5.3",
  "providers": {
    "zai": {
      "settings": {
        "baseURL": "https://api.example.com/v1",
        "apiKey": "{env:ENMAAS_KEY}"
      },
      "env": ["ENMAAS_KEY"],
      "models": {
        "glm-5.3": {
          "modelID": "rits/zai-org/glm-5-3",
          "limit": {"context": 1048576, "output": 131072},
          "compatibility": {"supportsDeveloperRole": false}
        }
      }
    }
  }
}
```

This routes the hosted model through the provider's OpenAI-compatible Chat Completions implementation, to `/v1/chat/completions`. The downloadable file also maps `deepseek/deepseek-flash` and `meta/muse-spark-open` to the exact hosted IDs. These provider IDs merge with OpenCode's catalog; other catalog entries may appear and need not be available through EnMaaS. GLM is text-only even if a catalog entry suggests otherwise. The supplied recipe relies on v2's built-in provider packages and model metadata; inspect the selected model before using images.

## Launch and smoke test

```bash
: "${ENMAAS_KEY:?Load your user key}"
opencode --standalone
```

In the TUI, use `/models`, select `zai/glm-5.3`, and ask `Reply with exactly: OK`. For another hosted model, select the corresponding local name from the download. Use a disposable project, and check the displayed provider/model. `--standalone` is a v2-only option for a private server; check your installed help if it is unavailable.

## Restart and rotate

OpenCode v2's background server retains its startup environment and configuration. Reloading your shell alone does not update it. For a standalone run, exit and launch again after loading the rotated key. For the service mode described by the supplied v2 recipe:

```bash
opencode service status
opencode service restart
```

Check `opencode service --help` for your build; ensure the restarted service receives the new protected environment. Avoid sharing raw diagnostic output that might contain request data.

## Roll back

Exit the standalone process or stop the service using your version's service controls. Restore the saved configuration (or remove only the entries you added), restore the previous credential environment, and restart. See [troubleshooting](../operate/troubleshooting.md) and the [shared model limits](index.md#choose-a-model-and-leave-room-for-output).
