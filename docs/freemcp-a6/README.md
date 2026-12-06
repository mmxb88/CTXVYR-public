# FreeMCP review: CTXVYR PyPI 0.1.0a6.post1

This review concerns **only the public PyPI release**, not the standalone a7 or R19 Linux pilot. Copyright (c) 2026 Maher Daoud Brikci; MIT. Experimental, local stdio, no network endpoint or model API key needed for local operation.

## Verified run

[Original GitHub Actions run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47627927226) on Ubuntu 24.04, Python 3.12.3, exact PyPI wheel SHA-256 `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`. All 51 hashed RECORD entries matched; 46 Python source files, no runtime package dependencies, MIT license file included. Installed from the downloaded wheel alone; no private repository checkout. See [recorded requests, responses and wheel inventory](evidence.json).

The run's overall conclusion was **failure** because its assertion required all four calls to succeed. Initialization, tools/list, describe, lookup and audit returned successfully; inspect returned `isError:true` with `cognitive_read_refused` on this fixture. No root cause has been established. The process returned zero and the SQLite file's SHA-256 was unchanged. The error is retained, not hidden. No claim of full MCP or security certification.

## Standard-mode inventory (actual tools/list response)

| Tool | Description as advertised | Arguments |
| --- | --- | --- |
| describe | Describe the pinned advisory cognitive session. | {} |
| lookup | Retrieve exact knowledge keys and current evidence. | keys: array of nonempty strings, maximum 32 |
| audit | Audit explicit rules and contradictions; not truth. | {} |
| inspect | Combine stability and logic diagnostics; not authorization. | {} |

All four advertise readOnlyHint=true, destructiveHint=false, openWorldHint=false. Static inspection of the exact installed source confirms that strict mode filters the list to describe and lookup; strict trust provisioning and strict end-to-end operations were not tested in this run. Do not bypass strict trust admission.

## Reproduce on a fresh Linux workspace

Use synthetic data only. The tested workflow is the original [qualification script](../../.github/workflows/freemcp-a6-proof.yml). The convenience fixture generator below extracts the same setup procedure into a separate script with an additional refusal to overwrite existing files; this standalone wrapper has not itself been independently rerun.

```sh
set -eu
git clone --single-branch --branch review/freemcp-a6-proof https://github.com/mmxb88/CTXVYR-public.git ctxvyr-review
KIT="$(cd ctxvyr-review && pwd)"
WORK="$(mktemp -d)"
cd "$WORK"
python3 -m venv .venv
P="$WORK/.venv/bin/python"
"$P" -m pip install --require-hashes --no-deps --only-binary=:all: -r "$KIT/requirements-pypi.txt"
"$P" -m pip check
"$WORK/.venv/bin/ctxvyr" --version
"$P" "$KIT/docs/freemcp-a6/prepare_demo.py"
sha256sum synthetic-journal/*.sqlite3 > before.sha256
"$WORK/.venv/bin/ctxvyr" mcp --config "$WORK/session.json" < "$KIT/docs/freemcp-a6/requests.jsonl" > responses.jsonl
sha256sum -c before.sha256
cat responses.jsonl
```

The fixture creates an existing SQLite journal using the installed Python Journal API and commits two synthetic constraints. The installed CLI generates the absolute session JSON (schema aco-local-v1, project freemcp-demo, source_epoch synthetic-epoch-1, observation time 2026-01-03T00:00:00.000000Z). The server then opens the journal read-only. The expected lookup result is region available with value Quebec, lease expired, missing missing, and action_authorized=false. The expired and missing keys have no returned value entry. The original audit response reported review_required. On the original run inspect refused with cognitive_read_refused; inspect this response separately rather than treating the process exit code as proof of all tools succeeding.

## Source and listing recommendation

The verified wheel includes the Python implementation required for the documented local MCP interface (including cli, config, journal, sdk, retrieval and mcp_stdio). The public wheel includes MIT-licensed runtime source; private research history and unreleased development branches are not required for this standard-mode demonstration. This is not a claim that the private research project is published in full.

Recommend the version-pinned PyPI alpha for the directory listing, with the above limitations disclosed and FreeMCP's independent decision pending. R19 and standalone a7 remain separate experimental distributions, not substitutes for this version's evidence.
