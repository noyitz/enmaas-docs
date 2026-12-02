# Validate a deployment

Use an isolated evaluation target or an approved maintenance window and ordinary synthetic users. Tests can spend provider credits, create credentials, alter budgets and revoke access. Obtain the relevant administrator approval before those operations. This documentation build runs no live provider or deployment tests.

## Acceptance sequence

| Check | Expected evidence |
| --- | --- |
| Exact installation | Record repository commits, image digests/revisions, configuration, platform version and TLS trust. |
| Infrastructure health | OpenShift workloads/PVCs/Routes ready, or RHEL rootless units active. Verify database connectivity and migrations. |
| External TLS | Hostname/certificate/CA validation succeeds through the endpoint clients actually use. |
| Authentication | An ordinary user succeeds; a missing, invalid or revoked key is rejected by the configured inference route. |
| Model routing | Exact supported model returns a response on each enabled dialect. Verify model identity; catalog visibility alone is insufficient. |
| Accounting | That user's usage and spend change after a known request; no attribution to an administrator or unrelated user. |
| Budget enforcement | A controlled exhausted-budget user is denied; separately check independent token/rate gates. Allow for documented caching and in-flight overshoot. |
| Key lifecycle | Issue and securely deliver a key, rotate it, confirm the replacement, revoke the old key and verify denial. |
| Offboarding | Deactivate a user; confirm all tracked keys and existing-session behavior meet your policy. Do not assume direct MaaS keys are tracked. |
| Recovery | Demonstrate application restart and restore from protected database/configuration backups in an isolated target. |

## Use the user-facing smoke tests

After replacing the example hostname and loading an ordinary key, follow [first connection](../use/quickstart.md). For a self-hosted deployment, choose an ID your own provider configuration serves; do not copy a hosted ID without configuring that upstream. For private CA deployments, add `--cacert` or the appropriate client trust configuration.

Test `/v1/messages`, `/v1/chat/completions` and `/v1/responses` separately if you expose all three. A single successful dialect does not establish tool, image or streaming compatibility. Inspect the complete response, reasoning fields and finish reason before calling an empty answer a transport failure.

## Repository validation assets

| Repository | Offline / local checks | Live checks |
| --- | --- | --- |
| Helm | `make lint template-all` validates chart values and route/runtime contracts. | `helm test` checks selected in-cluster endpoints; add external inference/accounting/lifecycle tests. |
| Mini | `python3 tests/mocked-provider.py --suite offline --engine podman` runs static and fixture checks with required tools installed. | See its [PriceTag validation guide](https://github.com/redhat-et/enmaas-mini/blob/ef48c9b83dce8ab82357ed85de532b86788aeab3/docs/testing/pricetag.md) for image/runtime and quota scenarios. |
| EnMaaS CLI | `make test-all` and `go vet ./...`; functional-tag offline tests use an explicit compiled `ENMAAS_BIN`. | Live OpenShift tests require the approved context/server/namespace and explicit mutation opt-in; see its [testing guide](https://github.com/redhat-et/enmaas-cli/blob/488e3115ef16cda777a805227c2baaa155fec703/docs/testing.md). |

The [CLI guide](../use/cli.md) explains which commands are safe reads and which require administrator or service credentials. A policy-decision request can write an audit record even if its name sounds read-only.

## Keep a qualification record

Record check names, expected/observed results, timestamps and exact source/image revisions. Keep response IDs and sanitized errors where useful; exclude keys, provider credentials, browser cookies, database URLs and unredacted logs. Label skipped checks and unresolved cleanup. A test against a local repair does not qualify a later published image automatically.
