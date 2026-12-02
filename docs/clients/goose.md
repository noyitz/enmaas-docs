# Goose

Use a declarative custom provider with Goose's OpenAI-compatible **Chat Completions** engine. The supplied recipe has no Goose version pin. Check `goose --version`, `goose run --help`, and the [official provider configuration source](https://github.com/block/goose/blob/main/crates/oi-kit-providers/src/declarative.rs) against your installed release; field support can differ.

## Configure

Follow the [shared credential setup](index.md#prepare-the-endpoint-and-credential). Create the directory below and back up any existing `custom_enmaas.json` before installing [custom_enmaas.json](../assets/configs/goose/custom_enmaas.json):

```bash
mkdir -p "$HOME/.config/goose/custom_providers"
```

Save the download as `~/.config/goose/custom_providers/custom_enmaas.json` and replace the example origin. Its essential fields are:

```json
{
  "name": "custom_enmaas",
  "engine": "openai",
  "display_name": "EnMaaS",
  "description": "EnMaaS hosted models",
  "api_key_env": "ENMAAS_KEY",
  "base_url": "https://api.example.com",
  "base_path": "v1/chat/completions",
  "models": [{
    "name": "rits/zai-org/glm-5-3",
    "context_limit": 1048576,
    "input_token_cost": null,
    "output_token_cost": null,
    "currency": null,
    "supports_cache_control": null,
    "reasoning": true
  }],
  "supports_streaming": true,
  "requires_auth": true,
  "preserves_thinking": true
}
```

Goose splits origin and operation path here: the intended request is `https://api.example.com/v1/chat/completions`. Do not add another `/v1` to the origin. The supplied snapshot placed `/v1` in both fields; this curated recipe separates them to make the intended route explicit. Confirm the resolved path with your installed version if it returns 404.

The download adds DeepSeek and Muse Spark with `supports_vision: true`; GLM stays text-only. Unknown cost fields are `null`, not a claim of zero pricing. `api_key_env` names the variable Goose reads, so no additional key alias is needed.

## Launch and smoke test

```bash
: "${ENMAAS_KEY:?Load your user key}"
goose run --provider custom_enmaas   --model 'rits/zai-org/glm-5-3' --text 'Reply with exactly: OK'
```

Use `goose configure` if your version requires provider registration or interactive selection, then choose EnMaaS. Keep the secret in the environment or the client's protected credential store, outside the provider JSON. Check that the selected model is the exact hosted ID rather than a catalog alias.

## Restart and rotate

Exit Goose, reload `ENMAAS_KEY` from protected storage, and launch again. Restart desktop processes as well as terminal sessions if both are running. If you used a credential store, update that entry too so an older saved key does not remain active.

## Roll back

Exit Goose, restore the previous provider file or remove the newly added file, and select your previous provider/model. Restore any provider selection changed by `goose configure`. See [key rotation](../use/keys.md), [limits](../use/limits.md), and [troubleshooting](../operate/troubleshooting.md).
