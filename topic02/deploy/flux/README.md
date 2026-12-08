# Flux objects for team __GRP__ (reference copy)

[FACILITATOR SETUP] These live in the **fleet repo** that Flux was bootstrapped from (namespace `flux-system`),
not in this team repo. They are copied here so the team can read them. Editing them here changes nothing.

- `gitrepository.yaml` - Flux watches this team's GitHub repo (branch main) with a read/write deploy key.
- `kustomizations.yaml` - three Kustomizations apply `deploy/overlays/dev|qa|prod` into three namespaces.
- `image-automation.yaml` - ImageRepository (scan GHCR), ImagePolicy (pick newest main-* tag),
  ImageUpdateAutomation (commit the new tag into deploy/overlays/dev).
