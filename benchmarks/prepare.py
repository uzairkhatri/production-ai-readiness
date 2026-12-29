"""Materialize regular source files from the pinned GitHub archives."""
from pathlib import Path, PurePosixPath
import sys
import tarfile
from urllib.request import urlopen


def prepare(root):
    for line in Path(__file__).with_name("sources.txt").read_text().splitlines():
        repo, tag, sha = line.split()
        target = root / repo.split("/")[1]
        target.mkdir()
        url = f"https://codeload.github.com/{repo}/tar.gz/refs/tags/{tag}"
        with urlopen(url, timeout=120) as stream, tarfile.open(fileobj=stream, mode="r|gz") as archive:
            if archive.pax_headers.get("comment") != sha:
                raise ValueError(f"Unexpected revision for {repo}")
            for member in archive:
                parts = PurePosixPath(member.name).parts[1:]
                if not member.isfile() or not member.name.endswith((".py", ".json")):
                    continue
                if not parts or ".." in parts or any("\\" in part or ":" in part for part in parts):
                    raise ValueError(member.name)
                dest = target.joinpath(*parts)
                dest.parent.mkdir(exist_ok=True, parents=True)
                with dest.open("xb") as out:
                    out.write(archive.extractfile(member).read())


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
