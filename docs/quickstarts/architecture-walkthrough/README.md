# Architecture overview

enMAAS Mini separates client access, model routing, and accounting:

```text
client → Praxis HTTPS gateway → provider or vLLM
             ↕ private service calls
        MaaS keys + PriceTag accounting
```

## Responsibilities

- **Client:** Uses a finite-lived key or JWT and never holds provider secrets.
- **MaaS:** Validates the user key when called by Praxis.
- **PriceTag:** Provides browser authentication, usage accounting and per-user USD admission decisions.
- **Praxis:** Terminates public TLS, calls private authentication/accounting services, selects the approved provider and injects provider credentials.
- **vLLM:** Optionally supplies a local OpenAI-compatible endpoint.

## Security boundary

The gateway is the only component with provider credentials. Remote access is
terminated with TLS at Praxis. Its inference pipeline validates user keys
through private MaaS and obtains PriceTag admission decisions before forwarding
to a provider. Browser sessions are checked by PriceTag. vLLM and management
ports remain private.

## Next step

Follow the [remote gateway with PriceTag guide](../remote-gateway-pricetag/README.md).
