# TLS and networking

Use an HTTPS gateway origin for clients and a separately identified dashboard/management origin. Replace the example names with DNS entries covered by your deployment certificates. Provider connections have their own TLS/authentication configuration; a gateway certificate does not authenticate an upstream provider.

## OpenShift

The example Helm values select `api.example.com` and `dashboard.example.com`. Create DNS records pointing at the approved ingress controller and use the platform's certificate-management procedure. The chart defaults to edge TLS termination and HTTP-to-HTTPS redirection. Verify both hostname coverage and the intended inside-cluster trust boundary; edge termination does not create end-to-end pod TLS by itself.

Use the chart's path allowlist. Inference routes, dashboard paths and management interfaces have different authentication contracts. NetworkPolicies, monitoring access and provider egress must match the cluster's CNI and operator requirements. Keep PostgreSQL and trusted MaaS interfaces private.

## RHEL

The published single-server profile exposes HTTPS on port `8443`; cloud and host firewall rules should restrict SSH and HTTPS to approved callers. Private Podman networks and host-loopback management listeners must not be opened through cloud security groups or a catch-all reverse proxy.

The default private CA lives at `/etc/praxis-pricetag/ca.pem`. Transfer that public certificate through a trusted channel, then configure clients to trust it:

```bash
export ENMAAS_CA_FILE="$HOME/.config/enmaas/ca.pem"
curl --fail --silent --show-error --cacert "$ENMAAS_CA_FILE" \
  https://gateway.example.com:8443/login -o /dev/null
```

The EnMaaS CLI uses `--ca-file` or `ENMAAS_CA_FILE`. Node-based clients commonly use `NODE_EXTRA_CA_CERTS`, and Python clients can have different trust-store variables. Check your client's TLS settings rather than assuming one variable applies to every runtime. Restart processes after changing their trust configuration. Do not use `curl -k`, disable verification globally or copy the server's private key to clients.

### Supplied certificates

Mini's `--tls-bundle /root/gateway-tls` expects a root-owned directory containing `server.pem` (certificate plus intermediates), `server.key` (mode `0600`) and `ca.pem`. Its validator also checks the gateway hostname, `localhost` and `127.0.0.1`; a public certificate covering only your DNS name does not satisfy that installer contract. Have the certificate owner review the SAN/trust requirements and use a compatible bundle; do not bypass checks to force installation.

### Identity-provider sign-in

Optional OIDC is a separate browser-authentication feature with an image-revision prerequisite. It neither provisions an identity provider nor creates an inference key automatically. The default published image described by the Mini guide predates that support. Follow the [source's external-auth guide](https://github.com/redhat-et/enmaas-mini/blob/ef48c9b83dce8ab82357ed85de532b86788aeab3/docs/quickstarts/remote-gateway-pricetag/external-auth.md) only with a separately qualified compatible image.
