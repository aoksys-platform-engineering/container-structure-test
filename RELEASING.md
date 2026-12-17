# Downstream releases

The Mend Renovate GitHub App maintains Go modules, Go itself, GitHub Actions,
Bazel modules, Docker images and the scanners used by the workflows. Install
the [Renovate app](https://github.com/apps/renovate) for this repository
explicitly (it is a fork), and enable GitHub's dependency graph and Dependabot
alerts. The app needs permission to read Dependabot alerts. Without these
settings Renovate cannot create vulnerability-alert PRs.

Ordinary updates are scheduled for early Monday in Europe/Berlin and have a
three-day minimum release age when the datasource provides release timestamps.
Renovate waits for its internal checks before opening a PR, so GitHub's
auto-merge cannot bypass the cooldown. Vulnerability alerts skip the schedule
and cooldown. Renovate opens PRs and enables GitHub auto-merge, including for major
updates. Auto-merge is safe only while `main` requires the GitHub Actions
checks `Integration`, `Security`, and `Bazel gate` and requires branches to be
up to date. Keep the `security` and `dependencies` labels present. The hosted
app's polling interval and GitHub scheduling may introduce delays.

The release workflow runs at 06:17 UTC every Monday if `main` has changed since
the latest downstream release. It also runs when a merged PR has the `security`
label, including a Renovate vulnerability-alert PR. Add the label before
merging a manually prepared security fix. A vulnerability without a merged fix
does not cause a release. Vulnerabilities outside GitHub's alerts, or without
an available fix, require manual attention.

Every release waits for the three required GitHub Actions checks on the exact
source commit, reruns the unit, synthetic image-pipeline and upstream Docker
integration tests, and performs source/binary vulnerability scans and gosec.
It publishes Linux binaries, Debian packages, checksums and SBOMs. A failed
check or scan prevents publishing.

Automatic tags use the upstream version in `.github/release-request.txt` and
increment the highest existing `-aoksys.N` tag. To release manually, dispatch
the **AOK Systems patch release** workflow on `main` with an unused tag. The
legacy `refresh=true` option is rejected: dependency changes must go through
tested PRs instead of being committed directly by the release workflow.
Changing `.github/release-request.txt` on `main` still requests its exact tag.
