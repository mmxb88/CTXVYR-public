# post2 release admission — review only

The inactive draft `publish-post2.yml.draft` was recorded at commit e2e1cff5efe13233873428c260e9c658edb04404. The tested candidate digest is b2795b9e86b3b04ba7b6d3dc46bd066aad88b0cc0592cb0908f9c758226bca18. The draft is not installed under .github/workflows, was not executed, and has no publishing authority.

Before activation:
1. Review package metadata and complete strict-mode and release usability qualification; confirm the exact candidate is intended for release. Any modification requires a new digest and fresh qualification.
2. In repository settings create environment pypi, require an independent authorized reviewer and prevent self-review; restrict deployments to the exact release tag ctxvyr-0.1.0a6.post2. If these protections cannot be configured, stop. Review tag protection and main branch protection as well.
3. Review the pinned upstream actions, run a build/transfer-only dry run, and verify the exact artifact received by a separate job. No OIDC permission during build or test.
4. Only after explicit owner approval, install the reviewed draft as .github/workflows/publish-post2.yml on the protected default branch, and configure the existing PyPI project ctxvyr with Trusted Publisher owner mmxb88, repository CTXVYR-public, workflow publish-post2.yml, environment pypi. Do not add permanent API credentials.
5. Verify the version has not already been uploaded, tag the approved commit, manually dispatch the exact tag with confirmation RELEASE-CTXVYR-0.1.0a6.post2, and require the protected environment approval. Refuse any digest or test mismatch. Do not skip existing files.
6. After publication independently verify the PyPI wheel checksum and PEP 740 publish attestation. Only then update the registry version and request VerifyMCP reevaluation. A publish attestation does not itself prove build reproducibility or security certification.

References: https://docs.pypi.org/trusted-publishers/adding-a-publisher/ ; https://docs.pypi.org/attestations/producing-attestations/ .

Current blockers: protected environment and PyPI publisher configuration not inspected or created, draft transfer and publish steps not exercised, no attestation generated. No release tag, payment or upload performed. Do not represent this draft as an active secure publication pipeline.
