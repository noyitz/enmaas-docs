# Documentation sources

The guides are checked against the following reviewed source snapshots. Source revisions anchor command and configuration contracts; they do not replace runtime qualification or imply a release support commitment.

| Source | Reviewed revision / scope | Used for |
| --- | --- | --- |
| [enmaas-helm](https://github.com/redhat-et/enmaas-helm/tree/ddbe7fe367843112201dfb8b638fe84e2aedc089) | `ddbe7fe` | Chart values/schema, OpenShift Routes, secret names, health checks, security defaults and image inventory |
| [enmaas-mini](https://github.com/redhat-et/enmaas-mini/tree/ad35641) | `ad35641` | Published single-server installer, private CA, rootless units, provider inputs and management helpers |
| [enmaas-cli](https://github.com/redhat-et/enmaas-cli/tree/e7168bf3fc48f2e7e8740528acf9a715b48d871e) | `e7168bf` | Commands, authentication, caller identity, custom CA, gateway discovery and validation discipline |
| Supplied hosted-service profile | Reviewed 2026-12-02 | Three hosted model IDs, dialects, authentication, request/context limits and known response behavior |
| Supplied client configuration snapshot | Reviewed 2026-12-02 | Six client recipes and sanitized JSON/TOML downloads; version scope is stated on each page |

## How to interpret examples

Deployment endpoints and user addresses use reserved example domains. Source-control and public official documentation links retain their real public hosts. Internal onboarding portals, actual service/cluster names, instance addresses, provider credentials and user keys are omitted.

Hosted limits are not universal self-hosted defaults. A downloadable configuration is an example you must adapt to your endpoint, model access and client version. Syntax/build checks do not establish live client, model, tool or deployment compatibility. The [compatibility page](compatibility.md) identifies pending source/image work.

## Updating a guide

Check changed flags/routes against implementation and schema, refresh structured examples and source anchors, build with strict internal-link checks, and inspect desktop/mobile pages. Record live tests only when actually executed on the exact source/image/platform combination. Keep unredacted evidence and credentials out of this public repository.
