# Security

GhostGreen executes code under the current account. Only run reviewed, trusted code. A fresh working directory is a convenience for repeatability. It cannot isolate files, networking, system resources, native extensions or subprocesses. Never use real credentials in fixtures.

Prefer `plan` before execution. Choose specific source, test and helper files. Use a disposable machine without credentials or sensitive mounts to review unfamiliar projects. Treat test results and files from untrusted contributors as untrusted data. Review the names of selected files before sharing a report. Raw runner output is suppressed and test IDs are opt-in.

CI should use read-only permissions, no persisted checkout credentials, pinned dependencies and bounded execution times. Avoid workflows that give untrusted code access to write tokens or secrets.

If you discover a security issue, use GitHub's private vulnerability reporting option if enabled. Otherwise contact the maintainer privately using a channel listed on their GitHub profile, or open an issue asking for a private reporting channel without sharing sensitive details. Include the affected version and a minimal, sanitized example in the private report.
