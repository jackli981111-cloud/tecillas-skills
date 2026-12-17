"""Package Tecillas mylifebook in the compatible persona-core/ ZIP directory."""

import argparse
from pathlib import Path
import zipfile

from install import FILES, INSTALLER, PACKAGE, checked_path


def build(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    contents = {}
    for name in FILES:
        source = INSTALLER if name == "install.py" else checked_path(PACKAGE, name)
        contents[name] = source.read_bytes()
    with zipfile.ZipFile(destination, "x") as archive:
        for name, data in sorted(contents.items()):
            entry = zipfile.ZipInfo("persona-core/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".command") else 0o100644) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.output)
