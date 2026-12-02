# Compatibility and evidence

**Reviewed: 2026-12-02.** This page separates the supplied hosted service profile, previously evaluated deployments, current repository contracts and pending changes. The self-hosted GPU section records a separate live evaluation; other entries retain their stated historical or source-review scope.

## Deployment profiles are not interchangeable

| Profile | What the guide describes | Boundary |
| --- | --- | --- |
| Hosted EnMaaS | Supplied model IDs, authentication, API dialects, 10 MiB body limit and client configuration snapshot | No new live inference or client compatibility test was run for these docs. Your endpoint/key/access are supplied by your service administrator. |
| OpenShift / Helm | Chart `2475993`, rendered values/resources and its default digest pins | Earlier OpenShift service/CLI evaluations do not prove every default chart management or revocation path. Run a fresh deployment acceptance test for your chosen images. |
| RHEL / Podman | Mini `ef48c9b`, its published-image single-server installer and operational helpers | Published Mini MaaS/PriceTag images differ from canonical Helm repositories. Prior RHEL validation applies to its recorded image/configuration set. |
| CLI current baseline | `488e311`, containing CLI PRs #1 and #2 | Optional bulk-key creation still has operator-owned behavior. The ownership correction is in PR #3. |
| Repaired evaluation candidates | Locally built service fixes and the CLI ownership-fix branch | An evaluation using local repairs is not evidence that a released canonical image contains those repairs. |

## Image and feature gates

Helm currently selects `quay.io/modden/enmaas-maas-api` from `redhat-et/maas-api` and `quay.io/redhat-et/pricetag-metering`. Mini's published profile selects different MaaS/standalone-metering image repositories. Both profiles use a reviewed Praxis image; that alone does not align their remaining contracts. Read exact digests and revision labels from the corresponding source, rather than copying this table as an image lock file.

At this review:

- [PriceTag PR #149](https://github.com/redhat-et/pricetag-metering/pull/149) merged, but a historical merge alone does not prove that later canonical image/runtime combinations preserve every standalone account feature. [PriceTag PR #172](https://github.com/redhat-et/pricetag-metering/pull/172) restores the standalone account controls evaluated during alignment and remains separate work.
- [MaaS API PR #3](https://github.com/redhat-et/maas-api/pull/3) addresses the bulk user-key revocation route needed by the evaluated lifecycle. Do not treat account deactivation as complete when key revocation fails.
- Mini's [metering alignment PR #81](https://github.com/redhat-et/enmaas-mini/pull/81) and [MaaS alignment PR #82](https://github.com/redhat-et/enmaas-mini/pull/82) are draft qualification work, not the normal published installation path.
- [CLI PR #3](https://github.com/redhat-et/enmaas-cli/pull/3) changes bulk key creation to per-user tracked issuance. Until your selected revision contains that fix, avoid the bulk-key path for recipient onboarding.

These are dated source-status notes, not permanent release requirements. Before deploying, check whether the relevant changes have merged, been published and passed the intended runtime profile. A merged PR is only one of those gates.

## Qualification boundaries

Historical RHEL work exercised isolated real service containers and CLI workflows. Some image-alignment checks used local service repairs. Historical OpenShift work and the CLI source repository retain their own capability/testing records. This site links those records rather than labeling an untested combination production-ready.

For each new target, record source commits, image digests, platform version, backend modes, TLS and provider configuration. Verify users, budgets, usage, key ownership and revocation, not just pod/container health. [Deployment validation](../deploy/validation.md) gives the sequence.

## Self-hosted GPU registration

**Live evaluation: 2026-12-02.** The [self-hosted model guide](../deploy/self-hosted-models.md) records a private Ubuntu 24.04 AWS DLAMI GPU backend connected to the RHEL gateway. It does not change the supplied hosted-service profile or qualify an OpenShift registration UI.

| Component | Evaluated source/runtime | Release boundary |
| --- | --- | --- |
| GPU backend | `g5.2xlarge` A10G; vLLM v0.30.0 digest and Qwen INT4 revision pinned in the guide | One text-only model, 32,768 context, one concurrent sequence; no general throughput, multimodal or client-tool certification |
| Local RHEL registry | Mini [`fad55f5`](https://github.com/redhat-et/enmaas-mini/commit/fad55f59a6a19b51f4613ab0782e34edcad089a2), including feature `dc2e5d1` and authenticated install-readiness fix | [Mini PR #88](https://github.com/redhat-et/enmaas-mini/pull/88) source candidate; no claim that the published Mini installer or images contain this feature |
| Registration CLI | CLI [`b68e2eb`](https://github.com/redhat-et/enmaas-cli/commit/b68e2eba53c73402cfcb1ca175f28d8961e252c9), documentation-only follow-up to validated implementation `affb7ec` | [CLI PR #4](https://github.com/redhat-et/enmaas-cli/pull/4); newer than the general CLI baseline; registration is separate from CLI PR #3 bulk-key work |
| Gateway services | Locally built PriceTag PR #172 source [`28cbf2c`](https://github.com/redhat-et/pricetag-metering/commit/28cbf2cdf36d95010e9dadbd00c4bd03f50dcfe2) and MaaS PR #3 source [`36f4b13`](https://github.com/redhat-et/maas-api/commit/36f4b13e1ba230aa66cb8b59e822169333cfe9c7); canonical Praxis image with metrics and authoritative body-model handling | Candidate service images, not proof of repaired published defaults |

Direct GPU and private gateway-to-backend probes returned answers and usage for Chat Completions and Responses; invalid upstream keys returned 401. Real CLI and browser workflows exercised register, update and remove. Gateway checks exercised streaming and Responses, positive GPU inference ledger spend and quota API agreement, plus continued access to baseline mock aliases. Anonymous and invalid keys returned 401, bare upstream-model spoofing was denied, unsupported Anthropic model routing returned 404, and the operator registry remained unavailable at the public gateway (404).

The final gateway acceptance run passed **20/20 checks**. An injected activation failure restored all seven managed configuration files byte-for-byte with their prior modes and pricing, then reactivated the gateway. No pending journal remained, and restarting the registry preserved the final `32768` context / `8192` output registration. The final Mini offline suite passed **27/27 checks**, including **16 registry tests**; the CLI source passed its full tests, vet and race checks.

This evidence applies to that candidate stack. Run the [acceptance sequence](../deploy/self-hosted-models.md#6-verify-through-the-gateway-as-an-ordinary-user) again after selecting your exact commits, image digests and configuration. Registry unit/offline tests and a strict documentation build are separate from those runtime checks. GPU boot enable and restart policy were inspected, but a host reboot, production load test, HTTPS registry reverse proxy and OpenShift registry deployment were not evaluated.
