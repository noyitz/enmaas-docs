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

[Deploy on OpenShift](openshift.md){ .md-button .md-button--primary }
[Deploy on RHEL](rhel.md){ .md-button }

## Before installation

Have an administrator-approved target, DNS/TLS plan, provider credentials and access to the intended upstream models. Decide who may issue user keys, set budgets, inspect usage and perform recovery. Review storage, database backup/restore and network isolation before putting users on a deployment.

The initial configuration is a starting point, not a capacity or availability guarantee. A single RHEL host and the bundled database are failure domains you must plan for. An OpenShift installation still needs database and provider capacity planning.

!!! warning "Check the image profile before onboarding users"

    Helm and Mini currently pin different MaaS and PriceTag image repositories. A shared product name does not make the images interchangeable. Standalone management and bulk-revocation compatibility work remains separate from core gateway health. Read [compatibility and evidence](../operate/compatibility.md) and qualify the exact image set before issuing credentials.

## What this documentation verifies

The OpenShift recipe is checked against the chart's values and rendered resources. The RHEL recipe follows the existing published-image installer and its validation assets. Historical OpenShift/RHEL evaluations inform the procedures, but building these docs does not execute a fresh deployment. [Deployment validation](validation.md) explains the acceptance checks to run on your own target.
