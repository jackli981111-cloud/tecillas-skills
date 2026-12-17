# Tecillas Skills · Agent installation

For an explicit request to install Tecillas Skills or mylifebook from GitHub, follow [INSTALL.md](INSTALL.md) and [install.json](install.json). Official repository: `jackli981111-cloud/tecillas-skills`. Use this release on the owner's local computer only. The checkout is source code. Copying SKILL.md alone cannot register a local hook.

Run `python3 -I -S -B install.py --agent` from the verified repository root (Windows: `py -3 -I -S -B install.py --agent`). Require exit 0 and JSON `ok: true`. Report which hosts are configured, any owner approvals still needed and whether capture is paused. Never inspect or transfer personal archive contents, change a trust setting or create a test memory.

For code development, use isolated temporary home directories and synthetic fixtures. Do not install into a real account for tests.
