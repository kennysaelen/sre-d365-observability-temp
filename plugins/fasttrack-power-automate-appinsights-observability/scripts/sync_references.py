"""Package canonical references inside every independently installed skill."""

import argparse
from pathlib import Path


FILES = ("telemetry-contract.md", "telemetry-queries.md")


def synchronize(root: Path, *, check: bool) -> list[str]:
    skills = sorted((root / "skills").glob("*/SKILL.md"))
    if not skills:
        raise ValueError(f"No skills found under {root}")
    stale = []
    for name in FILES:
        content = (root / "shared" / name).read_bytes()
        for skill in skills:
            target = skill.parent / "references" / name
            if not target.exists() or target.read_bytes() != content:
                stale.append(str(target.relative_to(root)))
                if not check:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content)
    return stale


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Fail on missing or stale copies")
    mode.add_argument("--write", action="store_true", help="Regenerate packaged references")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    stale = synchronize(root, check=args.check)
    for path in stale:
        print(f"{'Stale' if args.check else 'Updated'}: {path}")
    if args.check and stale:
        raise SystemExit(1)
    print("Shared references are synchronized.")


if __name__ == "__main__":
    main()
