# Deploy on OpenShift with Helm

Run these steps from a **cluster administrator workstation** with `oc`, Helm and Git. This recipe uses the chart's OpenShift mode, namespace-assigned UIDs and restricted security contexts. It does not grant privileged SCCs. The chart declares Kubernetes `>=1.28.0`; verify your OpenShift release, storage class and admission policies independently.

!!! warning "Infrastructure readiness is only the first gate"

    The chart and Mini's published RHEL profile currently select the same Praxis, MaaS and PriceTag digests. Their identity groups and management surfaces still differ, and those boundaries are listed on the [compatibility page](../operate/compatibility.md). Do not interpret `helm test` as proof that onboarding, accounting or offboarding works with every configuration.

## 1. Review the target and source

```bash
oc whoami
oc whoami --show-server
oc config current-context

# Clone into a new directory, then inspect the reviewed source.
git clone https://github.com/redhat-et/enmaas-helm.git
cd enmaas-helm
git checkout --detach ddbe7fe367843112201dfb8b638fe84e2aedc089
NAMESPACE=enmaas
oc create namespace "$NAMESPACE"
```

Stop if the context or namespace is not the intended target. The commit above anchors this documentation's chart contract; use a newer revision only after reviewing its values, images and migrations. Namespace creation is unnecessary if your platform team has already provisioned it. At `ddbe7fe`, `helm lint` and `helm template` succeed with this page's example values and render the Praxis, `enmaas-api` and `pricetag-metering` digests listed on the compatibility page.

## 2. Create the provider Secret

This minimal example enables an OpenAI upstream, not the separately operated hosted models in the user guide. Obtain the upstream credential through your secret manager. The following Bash sequence keeps the value out of shell history and command arguments:

```bash
umask 077
PROVIDER_DIR=$(mktemp -d)
read -r -s -p 'Upstream provider key: ' OPENAI_API_KEY
printf '\n'
printf '%s' "$OPENAI_API_KEY" > "$PROVIDER_DIR/openai.key"
unset OPENAI_API_KEY
oc -n "$NAMESPACE" create secret generic enmaas-provider-credentials \
  --from-file=OPENAI_API_KEY="$PROVIDER_DIR/openai.key"
```

After successful Secret creation, remove the temporary file according to your credential-handling policy. Do not commit it or pass an inference-user key in its place. Secret-store operators can provision the same Secret instead.

## 3. Prepare values, DNS and TLS

Download [openshift-values.yaml](../assets/examples/openshift-values.yaml) and save it outside the chart as `enmaas-values.yaml`. Replace `api.example.com` and `dashboard.example.com` with names covered by your ingress certificates and DNS. The example's `gpt-4o-mini` is a chart model entry: select models actually available to your provider account.

The explicit gateway hostname produces path-split Routes, such as the Chat Completions and Responses paths, rather than a single `enmaas-gateway` Route. Do not assume a fixed Route name to discover all endpoints. With both OpenAI and Messages providers and no explicit host, the chart can produce separate gateway hosts.

The chart defaults to edge TLS termination. The ingress certificate must cover the host names. Use the platform's certificate procedure; the values file does not provision DNS or acquire certificates. See [TLS and networking](tls-networking.md).

## 4. Render, inspect and install

Rendered manifests can include generated internal credentials. Keep them private:

```bash
umask 077
RENDERED=$(mktemp)
helm lint ./charts/enmaas -f enmaas-values.yaml
helm template enmaas ./charts/enmaas -n "$NAMESPACE" \
  -f enmaas-values.yaml > "$RENDERED"

# Review resources privately, especially Routes, image pins and persistent storage.
less "$RENDERED"

# Requires cluster access; hide Secret manifests in the dry-run output.
helm upgrade --install enmaas ./charts/enmaas -n "$NAMESPACE" \
  -f enmaas-values.yaml --dry-run=server --hide-secret
```

After the dry run and review, install into the approved namespace:

```bash
helm upgrade --install enmaas ./charts/enmaas -n "$NAMESPACE" \
  -f enmaas-values.yaml --wait --timeout 10m
```

Do not grant broader SCC/RBAC privileges just to get an image running. Inspect image UID support, PVC ownership, resource requests, admission events and configuration first. GitOps deployments should supply stable existing Secrets as described by the chart rather than repeatedly generating credentials from offline templates.

## 5. Check infrastructure and endpoint health

```bash
oc -n "$NAMESPACE" get pods,pvc,service,route
oc -n "$NAMESPACE" wait --for=condition=Available deployment \
  -l app.kubernetes.io/instance=enmaas --timeout=300s
helm test enmaas -n "$NAMESPACE" --logs
curl --fail --silent --show-error https://api.example.com/health
```

Inspect the admitted Route hosts and paths with `oc get route`; confirm they match your DNS and TLS configuration. An empty successful health response can be valid. Internal component health checks do not establish external authentication, model access or usage accounting.

## 6. Qualify users and inference

Follow [users, keys and budgets](../operate/users-budgets.md) using credentials appropriate to the selected PriceTag runtime. Then run [deployment validation](validation.md), including one ordinary-user inference call, usage attribution, budget denial and offboarding.

If a configured management endpoint is absent or key revocation fails, stop onboarding and resolve the image contract described on the compatibility page. Do not work around it by exposing trusted MaaS interfaces publicly or issuing every key under an administrator identity.

For external PostgreSQL, network policies, multiple providers and QoS, start with the chart's [reviewed examples](https://github.com/redhat-et/enmaas-helm/tree/ddbe7fe367843112201dfb8b638fe84e2aedc089/examples). Review backup, TLS, egress and service-account permissions before enabling those options.
