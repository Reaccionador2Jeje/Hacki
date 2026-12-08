# Hacki GitHub Bridge

## First version

The bridge is a standalone Python integration. It does not use ChatGPT's connected GitHub session.

### OAuth setup

1. Create a GitHub OAuth App in your GitHub developer settings.
2. Enable **Device Flow** in the app settings.
3. Set the OAuth App's public client ID locally:

   ```bash
   export HACKI_GITHUB_CLIENT_ID="your-public-client-id"
   ```

4. Start `GitHubDeviceFlow` and show the user the returned verification URL and one-time user code.
5. Poll until the user authorizes or the device code expires.

The initial scope is `public_repo`, limited to public repositories. Do not request broader scopes until a feature genuinely requires them.

### Token handling

- Never commit an OAuth token or client secret.
- Never print tokens or include them in exception messages.
- Keep tokens in memory for the current session, or use the operating system credential store.
- Do not put credentials in `.env` files committed to Git.

### Read operations

`GitHubClient` currently supports authenticated-user lookup, repository listing, repository metadata, and file metadata/content responses.

The Contents API may return base64-encoded file content. Decode it only after checking the response's `encoding` field.

### Write operations

The bridge currently has no remote write method. Before adding one:
1. show the exact repository, branch, path and diff;
2. request explicit user confirmation;
3. create a one-time approval with `ApprovalGate`;
4. consume that approval immediately before the write;
5. report the resulting commit and changed files.

Reading a repository never grants permission to modify it.
