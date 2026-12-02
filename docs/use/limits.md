---
title: Limits and compatibility
description: Hosted request limits, reasoning behavior, streaming, and tool restrictions
---

# Limits and compatibility

These limits describe the **provided hosted profile dated 2026-12-02**. They are
not universal endpoint defaults or guaranteed settings for new self-hosted
installations. Other providers and deployments can impose different limits;
ask your deployment administrator about your route. See [deployment](../deploy/index.md)
for installation guidance and [models](models.md) for the three hosted models.

## Request size and token budgets

| Limit | Provided hosted behavior |
| --- | --- |
| Request body | Bodies above 10 MiB are rejected with HTTP `413`. |
| Planned request size | 32 MiB is planned; it is not currently available as the default. |
| Context window | 1,048,576 tokens for each of the three hosted models. |
| Output budget | Must fit within remaining context and the model/provider output allowance. |

A 128K (131,072-token) output cap in a client is a practical ceiling, not a
gateway hard limit. Do not infer a universal maximum output allowance from the
context window. Other provider limits can differ.

Byte size and token count are separate limits. Long histories, image payloads,
and retained reasoning metadata can make a request exceed 10 MiB before the
context window is full. For `413`, compact history if your client supports it
or start a new session. Changing models may require dropping provider-specific
reasoning state. A larger token budget does not fix an oversized request body.

## Reasoning can use the output budget

A 512-token budget can be consumed by reasoning before the model emits visible
text. In Chat Completions this can produce empty `content` with
`finish_reason: "length"`. Inspect reasoning as well as visible text: Messages
can return `thinking` blocks, and Chat Completions can return
`reasoning_content`.

Increase the output budget, or lower reasoning effort if both the client and
model support that control. Use `max_tokens` for the Messages and Chat examples
and `max_output_tokens` for Responses. Raising the budget must still respect
remaining context and upstream limits; it does not guarantee a particular
response. See the [API examples](api.md).

## Streaming

GLM can emit `finish_reason` before its final content and reasoning deltas.
Strict SSE clients that stop at that field can truncate the answer. Use a client
that handles this behavior, or try a non-streaming request when diagnosing a
truncated turn. See [client guides](../clients/index.md).

## Tools and input compatibility

| Feature | Hosted behavior |
| --- | --- |
| Responses custom tools with a grammar format | HTTP `400`. |
| Hosted built-in web search | Not executed by the service. |
| GLM server-side tools and tool-injection requests | Unsupported; requests can return HTTP `400`. |
| GLM image input | HTTP `400`; GLM is text-only. |
| DeepSeek and Muse image input | Supported input modality; output is text. |

Client-side function tool calls and server-side execution are distinct. For a
client-side function call, the client runs the requested function and sends the
result back. That flow does not establish support for server-executed tools,
built-in web search, or grammar-formatted custom tools. Configure only tools
supported by the selected model, route, and client.

Keep GLM-specific sampling penalties and capability flags scoped to GLM. Do not
use them as a capability template for DeepSeek or Muse.

## Availability and errors

Some older Claude IDs return `404`. Consult the current `GET /v1/models` catalog
and your administrator for confirmed IDs instead of guessing replacements.
Discovery may omit working models for particular credentials, and it does not
establish entitlement. Confirm access before pinning a model locally.

For authentication errors, check the route-specific headers in [API usage](api.md)
and the lifecycle guidance in [keys](keys.md). For further diagnosis, see
[troubleshooting](../operate/troubleshooting.md).
