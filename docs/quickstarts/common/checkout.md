# Get the EnMaaS Mini checkout

The deployment scripts and configuration files used by these guides live in
[`redhat-et/enmaas-mini`](https://github.com/redhat-et/enmaas-mini).
This `enmaas-docs` repository contains the website; it does not contain the
application installers.

On the **administrator workstation**, with Git installed, clone into a new
directory and select the reviewed revision:

```console
git clone https://github.com/redhat-et/enmaas-mini.git
cd enmaas-mini
git checkout --detach ad356416fc127181139854c35070786818f05a4a
```

Run the chosen quickstart from this directory. If you already have this exact
reviewed checkout, enter it instead of cloning again. Keep this workstation
shell open: the guides use its connection variables for later SSH/SCP commands.
Use another revision only after qualifying its scripts, images and settings.

The all-in-one, remote HTTPS/JWT and vLLM guides transfer their required files
to `~/secure-single-server-deploy` on RHEL. The PriceTag guide archives the
commit into `~/secure-single-server`. Those transferred trees do not need Git.
The [RHEL published-image recipe](../../deploy/rhel.md) instead clones Mini
**on the RHEL host**; follow its host-side checkout step separately.

Ordinary all-in-one users use the installed launchers and need no checkout.
Remote HTTPS/JWT users following the Python launcher examples need this Mini
checkout on their own client machine too; run the commands above there.
