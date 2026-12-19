# Maintainer release checklist

This is a preparation checklist, not permission to publish. The public beta
and unpublished candidate are listed in the [README](../README.md).

1. Identify the exact source commit and package version (`marginkit-agent-ci`).
   Update the changelog, install instructions, and supported-version claims for
   that version. Review the benchmark scope and remove unsupported comparisons.
2. On the exact release source, check the unit, benchmark, and packaging jobs.
   Build a wheel and source distribution together in a clean environment.
   Run strict Twine checks and test the **same wheel bytes** on
   [every supported Python version](WHEEL_SMOKE.md). Keep the CI run IDs and
   artifact identifiers with the release evidence.
3. Generate a SHA-256 manifest over the exact reviewed wheel and source
   distribution. For the wheel, confirm it also matches the checksum from the
   clean-install matrix. Use the same reviewed files for release, not a rebuild.
   A checksum checks byte equality, not publisher identity.

   From a directory containing only the two reviewed distributions
   (Linux, GNU coreutils):

   ```sh
   sha256sum -- *.whl *.tar.gz > SHA256SUMS
   sha256sum -c SHA256SUMS
   ```

4. Review the package contents and sample outputs for sensitive data. Get owner
   approval for the exact commit, version, destination, and asset hashes before
   tagging, publishing, or announcing anything. Do not use an older workflow
   that rebuilds from a moving branch to publish these reviewed assets.
5. If approved, publish the reviewed files and checksum manifest alongside the
   tag pointing to the approved commit. Never replace assets under an
   existing release version. Download the public assets and verify their
   checksums and an isolated install before calling the release complete.
