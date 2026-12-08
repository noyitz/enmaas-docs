# Choose a deployment

Deploy the same service roles on OpenShift or RHEL: Praxis routes inference, MaaS manages API keys, PriceTag manages users and accounting, and PostgreSQL stores state. Model inference runs at your configured providers or on separately managed inference infrastructure.

| | OpenShift / Helm | RHEL / Podman |
| --- | --- | --- |
| Use when | You have a managed cluster and platform operations team. | You need a single-server gateway without Kubernetes. |
| Deployment source | [enmaas-helm](https://github.com/redhat-et/enmaas-helm) | [enmaas-mini](https://github.com/redhat-et/enmaas-mini) |
| Process management | Kubernetes Deployments, persistent storage, OpenShift Routes | Rootless Podman containers, systemd user units, Quadlets |
| Public entry points | Gateway and dashboard HTTPS hosts | HTTPS on port 8443 by default |
| Database | Bundled PostgreSQL or managed external databases | Local PostgreSQL container or explicit external database mode |
| Image compatibility | Chart's reviewed digest pins | Mini installer's reviewed published image/revision pairs |
| Disposable test host | Existing cluster or a new cluster | RHEL VM, including the [AWS test host](aws.md) helper |

[Deploy on OpenShift](openshift.md){ .md-button .md-button--primary }
[Deploy on RHEL](rhel.md){ .md-button }
[AWS test host](aws.md){ .md-button }

## Smaller and alternative profiles

The single-server installer covers more than the PriceTag profile described
here. The [deployment methods](../deployment-methods.md) page compares the
all-in-one Praxis gateway, the remote HTTPS/JWT gateway, the PriceTag profile
and optional vLLM inference, with links to each guide.

## Before installation

Have an administrator-approved target, DNS/TLS plan, provider credentials and access to the intended upstream models. Decide who may issue user keys, set budgets, inspect usage and perform recovery. Review storage, database backup/restore and network isolation before putting users on a deployment.

The initial configuration is a starting point, not a capacity or availability guarantee. A single RHEL host and the bundled database are failure domains you must plan for. An OpenShift installation still needs database and provider capacity planning.

!!! warning "Image identity is not the whole contract"

    At this review, Helm and Mini pin the same Praxis, MaaS and PriceTag
    digests. That alignment does not make their identity groups, management
    endpoints or enabled features interchangeable. Read
    [compatibility and evidence](../operate/compatibility.md) and qualify the
    exact image and configuration set before issuing credentials.

## What this documentation verifies

The OpenShift recipe is checked against chart `ddbe7fe` with `helm lint` and
`helm template`. The RHEL recipe follows the published-image installer at Mini
`ad35641` and was executed on a fresh RHEL 9.8 host on 2026-12-08, including a
real-provider completion, key lifecycle and quota read. That run is evidence for
the recorded digest and configuration set, not for every later image. See
[Deployment validation](validation.md) for the acceptance checks to run on your
own target.
