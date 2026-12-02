---
title: Inference APIs
description: Authentication and requests for Messages, Chat Completions, and Responses
---

# Inference APIs

Load `ENMAAS_KEY` from a secret manager or protected environment before running
these examples; the [quickstart](quickstart.md) includes an interactive Bash
prompt. Replace `https://api.example.com` with your gateway origin.

The following describes the **provided hosted profile as of 2026-12-02**. A new
self-hosted deployment needs its own provider and model configuration; these
models and limits are not installed automatically.

## Routes and authentication

| Method and path | Request dialect | Headers for authentication |
| --- | --- | --- |
| `POST /v1/messages` | Anthropic Messages | `x-api-key: $ENMAAS_KEY`, `anthropic-version: 2023-06-01` |
| `POST /v1/chat/completions` | OpenAI Chat Completions | `Authorization: Bearer $ENMAAS_KEY` |
| `POST /v1/responses` | OpenAI Responses | `Authorization: Bearer $ENMAAS_KEY` |
| `GET /v1/models` | Model discovery | Either header scheme above |

For JSON POST requests, also send `Content-Type: application/json`. Messages
requires its version header; Bearer authentication is not accepted on that route
when `anthropic-version` is present. OpenAI routes do not require that header.
Never send a key in a JSON body.

The gateway origin is `https://api.example.com`. An OpenAI client that appends
endpoint paths to an API base URL typically needs `https://api.example.com/v1`.
A client that appends `/v1/messages` needs the origin instead. Check your
[client's configuration](../clients/index.md) to avoid duplicating `/v1`.
Choosing a model name does not change the request dialect or endpoint.

## Messages: DeepSeek

```bash
curl --fail-with-body 'https://api.example.com/v1/messages' \
  -H "x-api-key: $ENMAAS_KEY" \
  -H 'anthropic-version: 2023-06-01' \
  -H 'Content-Type: application/json' \
  --data-raw '{
    "model": "rits/deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "max_tokens": 4096,
    "messages": [{"role": "user", "content": "Reply exactly OK"}]
  }'
```

The [quickstart](quickstart.md) shows GLM with Messages. Reasoning may be returned
in `thinking` blocks, alongside visible text blocks.

## Chat Completions: DeepSeek

```bash
curl --fail-with-body 'https://api.example.com/v1/chat/completions' \
  -H "Authorization: Bearer $ENMAAS_KEY" \
  -H 'Content-Type: application/json' \
  --data-raw '{
    "model": "rits/deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "max_tokens": 4096,
    "messages": [{"role": "user", "content": "Reply exactly OK"}]
  }'
```

## Chat Completions: Muse

```bash
curl --fail-with-body 'https://api.example.com/v1/chat/completions' \
  -H "Authorization: Bearer $ENMAAS_KEY" \
  -H 'Content-Type: application/json' \
  --data-raw '{
    "model": "rits/meta-models/Muse-Spark-Open-816B-A42B-NVFP4",
    "max_tokens": 4096,
    "messages": [{"role": "user", "content": "Reply exactly OK"}]
  }'
```

Chat Completions can expose reasoning separately as `reasoning_content`.
Do not assume an empty visible `content` means no output tokens were used.

## Responses: Muse

Responses uses `input` and `max_output_tokens`, rather than the Messages or Chat
Completions request body:

```bash
curl --fail-with-body 'https://api.example.com/v1/responses' \
  -H "Authorization: Bearer $ENMAAS_KEY" \
  -H 'Content-Type: application/json' \
  --data-raw '{
    "model": "rits/meta-models/Muse-Spark-Open-816B-A42B-NVFP4",
    "input": "Reply exactly OK",
    "max_output_tokens": 4096
  }'
```

The provided snapshot reports successful user verification of DeepSeek and Muse
on Messages, Chat Completions, and Responses. GLM is configured across all three
dialects; this guide does not claim a fresh live verification. Consult
[model availability](models.md) and [compatibility limits](limits.md) before
using advanced features.

## Discovery

Use either authentication scheme with `GET /v1/models`:

```bash
curl --fail-with-body 'https://api.example.com/v1/models' \
  -H "Authorization: Bearer $ENMAAS_KEY"

curl --fail-with-body 'https://api.example.com/v1/models' \
  -H "x-api-key: $ENMAAS_KEY" \
  -H 'anthropic-version: 2023-06-01'
```

Results depend on credentials and may omit working models. Neither inclusion nor
omission establishes entitlement. Confirm availability first, then pin exact
supported IDs locally. Older Claude IDs may return `404`; consult the current
catalog and administrator instead of guessing replacement IDs.

For errors, see [limits](limits.md) and
[troubleshooting](../operate/troubleshooting.md). For credential changes, see
[keys](keys.md).
