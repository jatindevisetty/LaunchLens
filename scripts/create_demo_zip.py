"""Rebuild the synthetic sample ZIP using only explicitly listed fixture files."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "Dockerfile", "compose.yaml", ".github/workflows/check.yml",
    "app.py", "requirements.txt", "README.md",
)


def build_demo_zip(improved=False) -> Path:
    source = ROOT / "sample_projects" / ("improved-app" if improved else "demo-app")
    output = ROOT / "sample_projects" / ("launchlens-improved.zip" if improved else "launchlens-demo.zip")
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for filename in FILES:
            entry = ZipInfo(f"demo-app/{filename}", date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            # Normalize line endings for identical archives on Windows and Unix.
            content = (source / filename).read_text(encoding="utf-8").replace("\r\n", "\n")
            archive.writestr(entry, content.encode("utf-8"))
    return output


if __name__ == "__main__":
    print(build_demo_zip())
    print(build_demo_zip(improved=True))
