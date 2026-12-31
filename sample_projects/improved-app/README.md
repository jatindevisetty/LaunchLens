# Improved demonstration

Same logical files as the risky demo. Removes privileged/root settings and the
synthetic password, declares health/restart policies and CPU/memory bounds, and
narrows workflow permissions. The image still uses a mutable version tag; that
finding intentionally persists. This is an educational fixture, not a production
template: for example the Flask development server and unpinned dependencies need
further production review beyond LaunchLens's current rule coverage.
