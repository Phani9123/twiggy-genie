# Deployment patch verification

This patch replaces selected files from the source archive of commit 4c8d90a.
It adds signup/login/logout, stored address and optional coordinates, canonical
confirmation_id, typed MCP outputs with MCP 1.29.0, deployment files, documentation
and the reviewed 25-intent BASELINE report. No .env or private raw traces included.

Verified here: catalogue equality and review metrics, Python syntax compilation,
seven offline eval checks, direct MCP output schema/identifier checks with
mocked service, a real Streamable HTTP SDK client against a mocked Commerce API,
signup/profile request schema checks, and bash start.sh syntax.
An inherited SOCKS proxy initially broke the SDK connection in the test
environment; direct client factory fixed it and the mock HTTP test passed.

Not verified here: installing the exact requirements into the user's venv,
PostgreSQL live signup/login and order checks, Docker build, frontend build with
the user's node_modules, real Gemini post-patch evaluation, public hosting or
incognito access. The working baseline reports remain unchanged. The operator
must execute the README test/build/deploy steps before claiming these pass.
