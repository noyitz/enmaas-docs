# Compatibility and evidence

**Reviewed: 2026-12-02.** This page separates the supplied hosted service profile, previously evaluated deployments, current repository contracts and pending changes. It does not report a new deployment executed while building this site.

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
