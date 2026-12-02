<div class="enmaas-hero" markdown>
<p class="enmaas-eyebrow">Enterprise Models as a Service</p>

# One gateway. Your models. Your deployment.

Connect applications and coding clients to model providers through a common API gateway. EnMaaS brings together API keys, usage accounting, budgets, and administration on OpenShift or a single RHEL host.

[Make your first request](use/quickstart.md){ .md-button .md-button--primary }
[Choose a deployment](deploy/index.md){ .md-button }

</div>

## Start with your task

<div class="grid cards" markdown>

-   **Use an existing service**

    ---

    Get a user key, check the connection, and select an exact model ID. Keep the gateway URL and key when switching models.

    [Run the smoke test](use/quickstart.md)

-   **Connect your coding client**

    ---

    Configure OpenCode, Pi, Goose, Codex CLI, Claude Code, or ChatGPT desktop. Match the API dialect and keep credentials out of configuration files.

    [Choose your client](clients/index.md)

-   **Deploy on OpenShift**

    ---

    Install the Helm chart with reviewed image pins, provider Secrets, persistent storage, and HTTPS Routes.

    [Follow the Helm guide](deploy/openshift.md)

-   **Deploy on RHEL**

    ---

    Run the gateway, key service, metering, and database with rootless Podman and systemd. No Kubernetes cluster is required.

    [Follow the Podman guide](deploy/rhel.md)

</div>

## Know which profile you are using

| Profile | Who configures it | What to expect |
| --- | --- | --- |
| Existing hosted service | Your service administrator | Your assigned endpoint, user key, models, policies, and [hosted-model behavior](use/limits.md). |
| OpenShift deployment | Your cluster/platform team | Helm-managed services and provider routes chosen by your values and image revisions. |
| RHEL deployment | Your host administrator | The published EnMaaS Mini single-server profile with its own reviewed image set. |

Examples use `api.example.com`, `dashboard.example.com`, and `gateway.example.com:8443`. Replace them with the endpoints provided by your administrator. These domains do not run EnMaaS.

Hosted model IDs and limits describe the supplied service profile. Deploying the software does not grant access to those upstream models or automatically reproduce that service's catalog. See [compatibility and evidence](operate/compatibility.md) before selecting images or relying on a capability.
