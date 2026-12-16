# AYON USD tester

This repository contains standalone validation tools for AYON USD Resolver
builds. The existing DCC smoke-test CLI remains available through
`python __main__.py`; the standalone performance harness is documented in
[`performance/README.md`](performance/README.md).

The performance harness runs without Maya or Houdini. It compares resolver
builds through mapping, resolver-cache, and AYON API workloads, validates
repeatable results before reporting speedups, and supports a deterministic
mock AYON server or a production URI corpus/live server.
