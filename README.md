# herm-build-project v0

This v0 focuses only on the local parent-side pipeline:

1. Clone a Node.js Git repo.
2. Resolve the checked-out commit SHA.
3. Prepare an input bundle.
4. Write manifest.json.
5. Leave the TEE phase as a visible placeholder.

Run:

```bash
python main.py --repo-url file:///absolute/path/to/demo-node-app
```

Expected output:

```text
workdir/<run-id>/
├── repo/
├── bundle/
│   ├── package.json
│   ├── package-lock.json
│   ├── src/
│   └── manifest.json
└── run.log
```
