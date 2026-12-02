# Troubleshooting

Start with the endpoint, API dialect, exact model ID and credential type. Do not paste keys, cookies, protected response files, database URLs or unredacted logs into an issue. Record a sanitized status, timestamp and request ID when available.

| Symptom | Check | Next step |
| --- | --- | --- |
| DNS, connection or TLS failure | Hostname, port, DNS, trust chain and certificate SAN | Use the approved CA; keep RHEL's `:8443`. Do not disable TLS verification. |
| HTTP 401 | Key validity, header, client environment captured at startup | Messages uses `x-api-key` with `anthropic-version`; OpenAI APIs use Bearer. Restart the client after rotation. |
| HTTP 403 | Account state, model authorization, USD/token policy | Use an ordinary user's scope; ask the administrator to inspect policy. Status shapes can vary by backend. |
| HTTP 404 | Full path, double `/v1`, exact model ID, route registration | Check the actual provider route and current model ID. An absent management API can be an image/runtime mismatch. |
| HTTP 400 | Unsupported request fields, tool types, images or model-specific settings | GLM is text-only; hosted grammar tools and server-executed tools have limits. Start with a plain text request. |
| HTTP 413 | Serialized request body size | The supplied hosted profile caps bodies at 10 MiB. Start a new/compacted session; 32 MiB is planned, not active. |
| HTTP 429 or capacity denial | Gateway rate policy and upstream/provider capacity | Inspect retry advice and apply bounded backoff for safe inference requests; do not automatically replay administrative mutations. |
| HTTP 5xx / admission unavailable | Provider connectivity, PriceTag, MaaS and database health | Find the failing component and credential boundary before restarting or widening access. |
| Success with empty visible content | Reasoning output and finish reason | Reasoning may use the token budget. Raise the output allowance or lower supported reasoning effort. |
| Stream cuts off early | SSE client interpretation | GLM can emit a finish reason before every delta. Compare with a non-streaming call and inspect the client's stream parser. |
| Model missing from catalog | Credential-dependent discovery | Confirm the exact hosted model is supported, then pin it in the client. A catalog entry is not an entitlement. |
| CLI unknown command/flag | Installed CLI revision | Compare `enmaas --version` and help with the [CLI guide](../use/cli.md). |
| Deactivation fails or leaves access | Key tracking, owner, pending revocation and backend route support | Reconcile account and every key; see [compatibility](compatibility.md). |

## Check a RHEL service

Run **on the gateway host**, from the reviewed Mini checkout, as an administrator. Use its rootless systemd helper:

```bash
sudo bash -c '
  source scripts/common/lib.sh
  as_service systemctl --user status pricetag-gateway.service \
    pricetag-metering.service pricetag-maas.service
'
```

Inspect the corresponding `journalctl --user -u UNIT --since '15 minutes ago'` through the same account/runtime environment. Logs can contain private data: review and redact them locally before sharing. The default local database has a separate unit; external mode requires inspection at the managed database service.

## Check OpenShift

Use your approved context and explicit namespace:

```bash
oc whoami --show-server
oc -n enmaas get pods,pvc,service,route
oc -n enmaas get events --sort-by=.lastTimestamp
helm -n enmaas status enmaas
```

Inspect the selected pod's current and previous logs privately. For pending pods, check resources, PVC binding, UID/SCC constraints and image-pull failures. Do not grant privileged SCCs or publish internal interfaces to make an error disappear.

## A mutation timed out

Account creation, key issuance, policy changes and revocation can be applied before a response fails. Read back identity and metadata through the same approved service context. Look for pending revocation, the generated key name/ID and confirmed progress. Recover undelivered credentials by revoking the exact affected key when needed; avoid blindly repeating the operation.
