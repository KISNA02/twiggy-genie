# Running the combined application

The private archive includes the source, original JSON inputs and built frontend. The Python server serves React, REST, SSE and the Streamable HTTP endpoint on one port. The default local URL is http://127.0.0.1:8000. The [Render preview](https://twiggy-genie-bfqp.onrender.com/) serves the same routes publicly over HTTPS.

## Verified here

- The combined app ran on Linux with a freshly seeded SQLite store. The React production build and all eight MCP operations passed locally.
- A production-mode Docker image was built and started on a loopback port with the original catalogue directory mounted read-only. Health returned 120 restaurants and 3,000 dishes. The official SDK discovered and called all eight tools, including placing and cancelling a simulated order.
- In this Cloud runtime, the ordinary Docker build failed to trust the dependency proxy's TLS chain. A temporary Dockerfile supplied the system CA bundle as a BuildKit secret to npm and pip during installation. No credentials or proxy certificates are baked into the project or image. Other networks can use the normal Dockerfile. The Render build used the normal Dockerfile. Compose remains untested.

## Local container

Generate a local secret with `python -m scripts.configure` and ensure data contains restaurants.json and dishes.json. Use Docker Compose v2 and `docker compose up --build` on a machine where port 8000 is available. The included Compose file uses a named state volume and a read-only catalogue. Stop with `docker compose down` to retain the volume. The Docker image excludes the catalogue. The evaluation runner reads intents.json on the testing machine.

## Host preparation

1. Use one worker. Set APP_ENV to production, generate an independent high-entropy JWT_SECRET, and supply the service's port to both the app and internal MCP client through PORT. Set PUBLIC_HOST to the exact hostname with no path or scheme. Use HTTPS and restrict allowed origins.
2. Mount the original JSON files privately and set DATA_DIR to that directory. Set DATABASE_URL to a persistent SQLite path. Back up before upgrades. The launcher upserts the catalogue and adds missing tables. Avoid multiple independent instances.
3. Keep AI_PROVIDER=demo to validate without billing. Enable a provider only after reviewing costs, permissions and data handling. Enable the unauthenticated evaluation-token endpoint only in a controlled evaluation environment. Disable it outside evaluation and add abuse protection before opening public access.
4. Configure reverse proxy streaming for /api/chat and /api/orders/{id}/events. Forward Authorization unchanged to /mcp. Avoid logging message bodies, preview IDs or bearer headers. Test that invalid authorization returns 401.
5. Verify /api/health, use scripts.smoke_test against the intended HTTPS URL, run the browser journeys, then confirm state persists across a restart. The repository's render.yaml is a paid hosting template and was not applied.

The local prototype has no OAuth authorization server, horizontal scaling or verified availability agreement. Keep any private source bundle, database, generated secrets and review screenshots out of a public repository.

## Free Render preview

Render deployed [revision 208486e](https://github.com/KISNA02/twiggy-genie/commit/208486e33e80a701848e11e8088fe4f47cab94b1) in Singapore on 22 December 2026. Automatic deploys are off. New source changes require a manual deployment of the reviewed version. The [verification notes](TESTING.md#render-preview) describe the remote checks.

[Render's free plan](https://render.com/docs/free) sleeps after 15 minutes without inbound traffic. The next visitor may wait about a minute. The workspace shares 750 free instance hours per calendar month. Bandwidth and build minutes also count against workspace quotas. Account-specific remaining allowances were unavailable. Free Render Postgres expires after 30 days, too early for a database created on 22 December to last through 31 January. No paid plan or separate database was provisioned.

Use a single Docker web service, the root Dockerfile, the free plan and HTTP health path `/api/health`. The paid disk template in `render.yaml` is separate. Use manual deploys for reviewed revisions. The container listens on Render's assigned port and reads its public hostname from Render. Set `APP_ENV=preview`, `ENABLE_EVAL=true`, `AI_PROVIDER=demo` and `DATABASE_URL=sqlite:////tmp/twiggy.db`. Keep a single worker. In this disposable mode the server generates a fresh random signing key in memory at launch. No JWT secret needs to be transferred. A restart invalidates all tokens. For durable hosting use production mode and a stable private key instead.

For hosts without a secret-file upload, configure `TWIGGY_CATALOGUE_XZ` in the service environment. A private provisioning process can pass the return value of `scripts.catalogue.pack(Path("data"))` directly to the host. It contains the two runtime tables encoded as compressed JSON. Encoding provides no secrecy. Never print the value or send it to the frontend. The original ZIP, evaluation cases and database are excluded. Without this variable the normal file importer remains in use.

The preview recreates the menu after spin-down. Accounts, carts and orders can disappear with the temporary SQLite file. After a reset return to sign-in and select **Try a demo** again. Use fictional information. The free preview cannot satisfy a persistent-storage requirement on its own. The service limits password hashing to two concurrent requests and caps demo creation at 120 requests per minute per production process. Those controls do not provide a comprehensive abuse prevention service.
