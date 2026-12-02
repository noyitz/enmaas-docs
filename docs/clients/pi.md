# Pi

Pi can define a custom EnMaaS provider using the OpenAI-compatible **Chat Completions** API. The supplied snapshot does not pin a Pi release; run `pi --version` and check the [official model documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md) for your installed version before using compatibility or sampling overrides.

## Configure

Load `ENMAAS_KEY` using the [shared setup](index.md#prepare-the-endpoint-and-credential). Back up `~/.pi/agent/models.json` and `~/.pi/agent/auth.json` if present. Merge [models.json](../assets/configs/pi/models.json) into the former and [auth.json](../assets/configs/pi/auth.json) into the latter, preserving other providers. Change the example endpoint. A minimal provider is:

```json
{
  "providers": {
    "enmaas": {
      "baseUrl": "https://api.example.com/v1",
      "api": "openai-completions",
      "models": [{
        "id": "rits/zai-org/glm-5-3",
        "reasoning": true,
        "input": ["text"],
        "contextWindow": 1048576,
        "maxTokens": 131072,
        "compat": {"supportsDeveloperRole": false},
        "samplingParams": {"frequency_penalty": 0, "presence_penalty": 0}
      }]
    }
  }
}
```

Use this command-backed entry in `auth.json`; it contains a command, not the key:

```json
{
  "enmaas": {"type": "api_key", "key": "!printenv ENMAAS_KEY"}
}
```

```bash
chmod 600 "$HOME/.pi/agent/auth.json"
```

The download includes all three hosted model IDs and explicit capabilities. Keep GLM's penalties at zero, as in the supplied recipe. No hosted price is embedded: Pi can display default or catalog cost estimates, which do not establish deployment pricing. The base URL ends at `/v1`; `openai-completions` appends `/chat/completions`, not `/responses`.

## Launch and smoke test

```bash
: "${ENMAAS_KEY:?Load your user key}"
pi --provider enmaas --model 'rits/zai-org/glm-5-3' -p 'Reply with exactly: OK'
```

For an interactive session omit `-p` and its prompt. Substitute either exact DeepSeek or Muse Spark ID from the [client index](index.md#choose-a-model-and-leave-room-for-output) to test that model. A successful text reply does not validate image or tool behavior.

## Restart and rotate

Exit Pi, load the new key into the protected environment, and start a new session. The command in `auth.json` reads the process environment, so an existing process cannot inherit later changes in its parent shell. If your version supports reloading models through `/model`, that still does not replace its inherited environment.

## Roll back

Exit Pi and restore both saved files, or remove just the `enmaas` entries if you added them to otherwise empty files. Restore the prior environment and relaunch with the provider you previously used. See [troubleshooting](../operate/troubleshooting.md).
