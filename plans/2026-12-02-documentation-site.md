# EnMaaS documentation implementation plan

Approved design: public GitHub Pages site for service users and deployment operators, with Use EnMaaS and Deploy EnMaaS entry points. An empty bootstrap commit on main enables PR-only site implementation. No custom tokens or live deployment changes.

## Implementation

- [ ] Build a pinned MkDocs Material environment, explicit navigation, accessible theme and Pages project-path support. Add PR validation and main-only deployment with the built-in GitHub token.
- [ ] Write independent client guides from the supplied harness examples, replacing service hostnames with example.com and removing internal-only onboarding links. Keep client versions and dialects explicit; protect credentials.
- [ ] Write connection, API, catalog and hosted-model limits pages from supplied service behavior. Keep hosted service policies distinct from self-hosted configuration.
- [ ] Verify OpenShift commands against Helm values/templates and RHEL commands against installer flags. Describe published-image differences and pending compatibility work honestly. Include TLS, ordinary-user onboarding, lifecycle/operations and deployment validation.
- [ ] Add content checks for private deployment hostnames, internal links, credentials, malformed example configurations and broken local links. Build in strict mode and inspect desktop/mobile rendering with Playwright.
- [ ] Independently review source contracts and rendered navigation. Open a PR with validation evidence, enable Pages with Actions as the source, and check Actions/CodeRabbit. Publishing the content follows merge of the site PR; do not merge without authorization.

## Sources and decisions

Use public source repositories enmaas-helm, enmaas-mini and enmaas-cli as executable contract references. Supplied hosted gateway/model details are a dated service profile, not universal guarantees for a self-hosted deployment. The provided client snapshot is reference material; do not publish private service endpoints or internal support routes. Do not copy credentials or claim a live model/deployment test without executing it.
