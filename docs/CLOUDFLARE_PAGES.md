# Hacki on Cloudflare Pages

Hacki's browser UI is a static site in `apps/web`. Model inference remains on the user's own device; Pages does not host or execute the model.

## Deploy with Cloudflare Git integration

1. In Cloudflare, open **Workers & Pages → Create → Pages → Connect to Git**.
2. Select `Reaccionador2Jeje/Hacki`.
3. Set production branch to `main`.
4. Set the build command to empty (no build is required).
5. Set the build output directory to `apps/web`.
6. Save and deploy.

The repository includes `wrangler.toml` with the Pages output directory and `apps/web/_headers` with basic browser security headers.

## Deploy with Wrangler

Requires a Cloudflare account and an API token with Pages edit permissions:

```bash
npx wrangler pages project create hacki
npx wrangler pages deploy apps/web --project-name hacki
```

For CI deployment, store `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` as GitHub Actions secrets and use Wrangler. Do not commit tokens.

## Connect a local prototype

1. Install and prepare the CLI: `npm install -g @atdev/hacki-cli`, then `hacki setup`.
2. Download and extract a checkpoint artifact from the Hacki Training workflow.
3. Run `hacki serve --checkpoint ./artifacts/hacki.pt` on the computer running the model.
4. Open the deployed Pages site and set the runtime URL to `http://127.0.0.1:8765` in Settings.

The web app and runtime must be opened in a browser on the same device. A Pages website cannot access a model running on a different device through localhost. The local runtime deliberately refuses public network binding.
