# Whole-engine baseline

Nine cross-module tests passed against the native modules retrieved from the deployed ctxvyr-native-context Worker. Covers transitive blockers, cycles, completion evidence, unverified caller evidence, missing dependencies, unresolved disagreements, repeated attempts, mandatory context retention across six byte budgets, determinism and project isolation. These are bounded examples, not exhaustive correctness or commercial readiness.

Run with the deployed snapshot on PYTHONPATH and runpy.run_path, from outside cloud/native so the partial local aco package does not shadow the deployed modules. Initial direct-script execution failed due to that import-path collision; the corrected invocation passed all nine.

Next engineering work: measure local token estimator error against supported tokenizers; evaluate note selection against explicit task relevance; design authenticated persistent context separately from public temporary snapshots; extend temporal loop analysis beyond fixed snapshots. Do not claim these capabilities implemented. Private OIDC work remains separate.
