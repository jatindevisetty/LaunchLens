# Streamlit Community Cloud deployment

Repository: https://github.com/jatindevisetty/LaunchLens

## Deployment settings

- Repository: `jatindevisetty/LaunchLens`
- Branch: `main`
- Main file: `cloud/streamlit_app.py`
- Python: **3.13**, matching the tested local major/minor version
- Secrets: **none required**
- App URL: choose an available name such as `launchlens-jatin`

At https://share.streamlit.io, sign in, choose Create app, select the existing
GitHub repository, enter the settings above and deploy. The account owner should
review/complete authentication, GitHub permissions and any account terms.

The cloud entry point runs the same trusted application and deterministic engine.
Community Cloud loads the cloud/.streamlit/config.toml overrides after the root
configuration, so the hosted listener uses 0.0.0.0 while the ordinary local entry
keeps its loopback-only setting. Runtime dependencies are pinned in
cloud/requirements.txt; no Windows-specific packages or Docker are required.

## Hosting behavior

Uploads are processed in server memory, not on the visitor's computer. Use this
public college demonstration with bundled demos or non-sensitive files. Results
are kept in the visitor's Streamlit session; there is no scan-history database.
The hosted renderer does not use the shared PDF cache. Refreshing/reconnecting can
reset a session, so download a PDF before leaving. This is not an authenticated
production service or a guarantee of secure memory erasure.

PDF generation uses the built-in Helvetica fallback where Windows Arial is absent.
Unsupported glyphs are shown as ?. The existing input/workload limits still apply;
Community Cloud resource limits, rate limits and idle behavior can affect availability.

## Check after deployment

1. Run Risky application: 64/100, 10 findings, NO-GO.
2. Run Improved application: 99/100, 1 finding, GO WITH CHECKS.
3. Download a PDF and open it.
4. Confirm there is no history checkbox or AWS section.
5. Open a separate private browser session and confirm it starts without previous results.

If deployment fails, inspect the app logs and check that the main file is the
cloud entry point, Python is 3.13, and the runtime requirements were installed.
There are no API keys to add. Local tests do not constitute a verified live Linux
deployment; the checks above must also pass on the actual hosted app.

## Official references

- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/status
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies
