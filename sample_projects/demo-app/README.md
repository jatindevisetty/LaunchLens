# LaunchLens sample application

Synthetic test fixture for upload and static inspection. Do not deploy this
configuration: root USER, privileged mode and broad workflow permissions are
intentional examples for the implemented analysis rules. The password value is a fake
placeholder. LaunchLens does not build or execute this project or install Flask.

Upload launchlens-demo.zip using ZIP archive and select Run preflight audit.
Expected version 1 results:

- 5 accepted text files.
- 1 skipped file (this Markdown README is not a supported input format).
- 0 incomplete parses.
- 3 parsed configurations: Dockerfile, Compose and GitHub Actions workflow.
- 2 source/manifests without deployment parsers: app.py and requirements.txt.
- 10 findings; overall 64/100; NO-GO; three confirmed high-security blockers.

Compare against launchlens-improved.zip: 1 remaining mutable-image finding,
99/100, GO WITH CHECKS. These results come from actual rules. To demonstrate a
parsing failure, use Direct text, filename compose.yaml, and content `services: [`.
