# Manual releases

Pushing a commit or a tag never publishes a release. The Windows build is a portable Python source bundle. It requires Python 3.12 with Tk.

For a manual upload, follow the checklist below. Alternatively, after step 2 a maintainer can run **Manual release** in Actions on main. Supply the exact version tag and reviewed commit SHA. This explicit action verifies both main workflows, builds and checks the bundle, then creates the tag and publishes the release with checksums. There is no push, tag or schedule trigger.

1. Update VERSION and CHANGELOG.md in a pull request. Review the diff and wait for Dibs CI and Python security analysis.
2. After merge, verify the exact main commit and its checks. Download the Dibs-windows artifact from that run. Extract the outer Actions archive.
3. Check the inner ZIP with `Get-FileHash -Algorithm SHA256 dist/*.zip` against SHA256SUMS from the same build, adjusting the path to the extracted files. Run native.py from the extracted bundle.
4. On GitHub, create a release targeting the verified commit with a new tag matching VERSION prefixed by v. Include tested environments, known issues, prerequisites and the changes. Mark alpha, beta and rc versions as pre-releases.
5. Attach the ZIP and SHA256SUMS when available. GitHub also provides automatic source archives. Verify the public tag points to the reviewed commit. Never move a published tag. Fix problems with a new version.
