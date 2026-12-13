# Releasing

Releases are built and published by [.github/workflows/release.yml](../../.github/workflows/release.yml)
when a version tag is pushed. Nobody uploads ZIPs by hand.

## Every release

1. In one pull request: set `VERSION` (for example `0.2.1`), add a matching `## 0.2.1` section to
   `CHANGELOG.md`, and update user guides if behavior changed. Run the checks in
   [build-and-test.md](build-and-test.md).
2. Record any native results in the [acceptance checklist](../shared/acceptance-checklist.md) and
   [validation status](../shared/validation-results.md). Be explicit about what is still unverified.
3. Merge, then tag the merge commit and push the tag:
   ```bash
   git tag -a v0.2.1 <merge-sha> -m "v0.2.1" && git push origin v0.2.1
   ```
4. The release workflow then:
   - checks that the tag matches `VERSION`
   - runs the unit tests, builds the packages and runs every package check and launcher smoke test
   - creates [build provenance attestations](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations)
     for the ZIPs and metadata
   - publishes the GitHub release with that version's CHANGELOG section as notes and uploads
     `GH_CLI_Linux.zip`, `GH_CLI_Mac.zip`, `GH_CLI_Windows.zip`, `GH_CLI_Workstation_Setup.zip`,
     `SHA256SUMS.txt` and `release-metadata.json`
5. Open the README download links and confirm they serve the new version.

A version with a hyphen (for example `0.3.0-rc.1`) is published as a **pre-release**, so the
README's `releases/latest/download/...` links keep pointing at the last stable version. Never edit
an already published release; issue a new version for fixes.

Users can verify a download came from this repository's workflow:

```bash
gh attestation verify GH_CLI_Linux.zip --repo gsutay/gh-cli-oauth-setup
```

## Download links

The README links to `https://github.com/gsutay/gh-cli-oauth-setup/releases/latest/download/<asset>`.
Keep the asset names unchanged across releases so those links never break; the package's
`VERSION` file and `release-metadata.json` identify the version.

Don't point users at GitHub's automatic **Source code (zip)**: it's the development tree, not an
installer package.

References: [linking to releases](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases),
[managing releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
