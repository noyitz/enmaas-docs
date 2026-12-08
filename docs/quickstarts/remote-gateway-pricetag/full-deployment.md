# Gateway with external identity and observability

Use the same RHEL gateway installer and provider-management commands as the
[one-node quickstart](README.md). Add external service inputs before installation;
do not put real credentials into the disposable local Podman fixture.
OIDC has [no qualified path at Mini `ad35641`](external-auth.md#browser-sign-in-with-oidc);
keep API-key browser login when using that baseline. The linked multi-host
coordinator is evaluation tooling and does not remove those OIDC blockers.

## Prepare the services

| Service | Required contract | Setup |
| --- | --- | --- |
| OIDC issuer | Deferred: compatible source, MaaS TLS and installer qualification required | [Gateway OIDC and supplied TLS](external-auth.md) |
| Gateway HTTPS | Server certificate/key matching its client and health-check names | [Supplied TLS bundle](external-auth.md) |
| Observability | Private OTLP ingestion with role-specific client certificates; authenticated dashboards | [Observability service and gateway relay](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/external-services/observability-rhel.md) |
| PostgreSQL | Local by default; separate MaaS and metering credentials for external databases | [External PostgreSQL](external-database.md) |

Keep databases, ingestion and management interfaces private. Only client-facing
HTTPS and source-restricted SSH should be externally reachable. Trust the public
CA explicitly when using private certificates; keep CA signing keys off hosts.
Sharing an issuer does not synchronize PriceTag roles and observability groups.

## Install and configure

1. Prepare RHEL and copy the reviewed checkout using the [quickstart](README.md).
2. Prepare any [supplied gateway certificate](external-auth.md#use-a-supplied-gateway-certificate)
   and the separate required private MaaS bundle. Skip OIDC inputs at this
   baseline; there is no compatible revision to select in this recipe.
3. Run the gateway installer with those inputs. Use hidden provider prompts, or
   [headless mode](headless.md) with private key files. Configure real providers
   using [provider management](providers.md).
4. Create local identities and validate API-key browser login and each role.
   Defer issuer identity registration until an OIDC-capable deployment has
   passed the qualification described in [external authentication](external-auth.md).
5. Install the [gateway telemetry relay](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/external-services/observability-rhel.md)
   with its own client certificate. Verify metrics, logs and inference traces in
   the [monitoring dashboards](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/external-services/monitoring.md).
6. Issue an inference key and configure [your client](clients.md). Browser SSO
   credentials and inference keys are separate.

Existing compliant external services can be used. The dedicated Keycloak and
observability installers under `tests/` are evaluation tooling, not a qualified
production identity/observability lifecycle manager.

## Test the complete layout

For the complete [Terraform → installation → benchmark → real-provider flow](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/terraform/testing-story.md),
start with the testing walkthrough. If Terraform hosts already exist, continue
with its service-configuration handoff; do not provision them again.

For fresh dedicated hosts, the [three-host coordinator](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/external-services/three-host-install.md)
installs a mock gateway, test users and remote services from one protected
configuration. It invokes the gateway installer headlessly; do not also run
the one-node fresh installer on the same host. Review its offline plan before applying. It creates no cloud
resources and refuses pre-existing deployment state.

Before sharing access, validate role boundaries, authenticated inference,
private ingestion, populated telemetry, host firewall/SELinux and restart
behavior. Local checks do not establish separate-host RHEL or unrestricted
public-access readiness. The coordinator records that acceptance remains open. Use the
[deployment security checklist](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/external-services/security-acceptance.md),
including the separate administrator-MFA gap.
