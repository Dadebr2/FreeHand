# Windows preview releases

A direct push or PR merge into `windows-native` in `Dadebr2/FreeHand` builds the Windows x64 installer from that push's
exact commit. A manual run on the branch builds and verifies the same files as Actions artifacts. Only a push can publish.
To enable public previews, set the repository Actions variable `FREEHAND_PUBLISH_PREVIEWS` to `true`.
Without this opt-in, builds remain Actions artifacts and no GitHub release or tag is created.

1. Update the version consistently in `src/freehand/__init__.py`, `src/freehand/runtime/agent.py`,
   `desktop/package.json`, and `desktop/package-lock.json`. Use a version greater than the versions you intend to update.
2. Check the Windows installer run after the merge. The build smoke tests the bundled CLI and T3 ACP launcher,
   verifies `latest.yml` against the Windows installer, and generates `SHA256SUMS.txt`. The publisher takes only
   the verified artifact from that run. Its `GITHUB_TOKEN` needs permission to create refs and releases in the fork.
3. The publishing job reserves `v<version>` at the build SHA, uploads the installer, its blockmap, `latest.yml`,
   and `SHA256SUMS.txt` into a draft, then checks GitHub's SHA-256 digests before making it public as a prerelease.
   The Windows preview client selects the release by version and reads `latest.yml` under the tag's download URL.
   It requires GitHub's installer digest and verifies the installer before running it. The stable client excludes
   prereleases. This job publishes Windows assets only and does not mark the release as GitHub's latest stable release.

An existing tag, draft or public release for the version is left intact, even if the tag points to the same commit.
The explicit multiplatform workflow shares the tags and the publication lock. Choose one workflow per version.
A token created for this workflow does not trigger the separate PyPI tag workflow when it creates the Git tag.

If an upload or digest check fails, the version can be left with a tag and an unpublished draft. Check the job log,
release state and tag SHA before acting. If the release was never public and these were created by the failed run, a
maintainer can remove its draft and tag and rerun all jobs for the original push. If a queued publication is canceled,
rerun the push workflow for that SHA after the other release run ends. Use a fresh version to correct a published build.
