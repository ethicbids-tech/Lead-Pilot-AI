"""Scan every layer of a Docker image archive (`docker save`) for secrets and sensitive files.

Coverage:
- Inspects all layers in `manifest.json` (including files deleted in higher layers).
- Checks normalized archive paths under scoped directories (`app/`, `root/`, `tmp/`, `etc/`)
  for forbidden filenames (`.env`, non-example `.env.*`, `.pem`, `.key`, `.p12`, `.pfx`,
  `.db`, `.sqlite`, `.sqlite3`), exempting only public CA trust certificate locations
  (`etc/ssl/certs/`, `etc/ca-certificates/`, `usr/share/ca-certificates/`, and
  `certifi/cacert.pem`) from the filename-only rule.
- Scans file contents (up to `MAX_CONTENT_SCAN_BYTES` = 5 MiB) across scoped directories
  (including public CA trust paths and `certifi/cacert.pem`, excluding non-cert `etc/ssl/`
  only? No — scans `etc/ssl/` too!) for defined secret patterns:
  RSA/EC/OpenSSH/PKCS8 private-key headers, `leadpilot_ci_password`, `RESEND_API_KEY=re_...`,
  and hardcoded `SECRET_KEY` assignments (excluding the known placeholder `change-me-in-production`).

Limitations:
- Detects only the defined filename rules and regex patterns, not arbitrary high-entropy strings.
- Skips content inspection for regular files larger than `MAX_CONTENT_SCAN_BYTES` (5 MiB),
  while still checking their filenames and reporting how many oversized files were skipped.
- Never prints matched secret values to stdout/stderr.
"""

from __future__ import annotations

import io
import json
import posixpath
import re
import subprocess
import sys
import tarfile
from dataclasses import dataclass

MAX_CONTENT_SCAN_BYTES = 5 * 1024 * 1024

SCOPED_DIRS = ("app/", "root/", "tmp/", "etc/")
PUBLIC_CA_PREFIXES = (
    "etc/ssl/certs/",
    "etc/ca-certificates/",
    "usr/share/ca-certificates/",
)

FORBIDDEN_NAMES = re.compile(
    r"(^|/)(\.env($|\.(?!example$|.*\.example$).*)|.*\.(pem|key|p12|pfx|db|sqlite|sqlite3))$",
    re.IGNORECASE,
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    (
        "private_key_header",
        re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    ),
    ("ci_db_password", re.compile(rb"leadpilot_ci_password")),
    (
        "resend_api_key",
        re.compile(rb"(?:RESEND_API_KEY\s*=\s*['\"]?re_[A-Za-z0-9_]{8,}|\bre_[A-Za-z0-9]{20,}\b)"),
    ),
    (
        "hardcoded_secret_key",
        re.compile(
            rb"(?m)^\s*SECRET_KEY\s*(?::\s*str\s*)?=\s*['\"]?(?!change-me-in-production\b)[^\s'\"#]+"
        ),
    ),
)


class LayerScanError(RuntimeError):
    """Raised when the Docker image archive or any layer cannot be inspected."""


@dataclass(frozen=True)
class ScanResult:
    layers_scanned: int
    files_scanned: int
    oversized_skipped: int
    findings: tuple[str, ...]


def normalize_archive_path(raw_name: str) -> str:
    """Normalize a tar member path to a clean relative POSIX path."""
    cleaned = raw_name.replace("\\", "/").lstrip("/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    normalized = posixpath.normpath(cleaned) if cleaned else ""
    if normalized == ".":
        return ""
    return normalized.lstrip("/")


def is_public_ca_path(norm_path: str) -> bool:
    """Return True only for known public CA trust certificate locations."""
    return (
        norm_path.startswith(PUBLIC_CA_PREFIXES)
        or norm_path == "certifi/cacert.pem"
        or norm_path.endswith("/certifi/cacert.pem")
    )


def scan_image_archive_bytes(archive_bytes: bytes) -> ScanResult:
    """Scan all layers inside a `docker save` tar archive."""
    if not archive_bytes:
        raise LayerScanError("Empty Docker image archive")

    try:
        outer = tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:*")
    except (tarfile.TarError, EOFError, OSError) as exc:
        raise LayerScanError(f"Corrupt or unreadable Docker save archive: {exc}") from exc

    with outer:
        try:
            manifest_member = outer.getmember("manifest.json")
        except KeyError as exc:
            raise LayerScanError("Missing manifest.json in Docker save archive") from exc

        manifest_file = outer.extractfile(manifest_member)
        if manifest_file is None:
            raise LayerScanError("Unable to extract manifest.json from Docker save archive")

        try:
            manifest = json.loads(manifest_file.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LayerScanError(f"Malformed manifest.json: {exc}") from exc

        if (
            not isinstance(manifest, list)
            or not manifest
            or not isinstance(manifest[0], dict)
            or not isinstance(manifest[0].get("Layers"), list)
            or len(manifest[0]["Layers"]) == 0
        ):
            raise LayerScanError("manifest.json contains no image layers")

        layers: list[str] = manifest[0]["Layers"]
        findings: list[str] = []
        layers_scanned = 0
        files_scanned = 0
        oversized_skipped = 0

        for idx, layer_path in enumerate(layers):
            try:
                layer_file = outer.extractfile(layer_path)
            except KeyError as exc:
                raise LayerScanError(f"Missing layer blob in archive: {layer_path}") from exc
            if layer_file is None:
                raise LayerScanError(f"Unreadable layer blob in archive: {layer_path}")

            try:
                with tarfile.open(fileobj=layer_file, mode="r:*") as layer_tar:
                    layers_scanned += 1
                    for member in layer_tar.getmembers():
                        norm_name = normalize_archive_path(member.name)
                        if not norm_name:
                            continue

                        in_scoped_dir = norm_name.startswith(SCOPED_DIRS)
                        public_ca = is_public_ca_path(norm_name)

                        # Public CA exception applies ONLY to the forbidden-filename rule.
                        if in_scoped_dir and not public_ca and FORBIDDEN_NAMES.search(norm_name):
                            findings.append(f"layer[{idx}] forbidden filename: {norm_name}")

                        # Content-level secret detection runs independently, including on public CA paths.
                        if member.isfile() and member.size > 0 and (in_scoped_dir or public_ca):
                            if member.size > MAX_CONTENT_SCAN_BYTES:
                                oversized_skipped += 1
                                continue
                            extracted = layer_tar.extractfile(member)
                            if extracted is None:
                                raise LayerScanError(
                                    f"layer[{idx}] unreadable regular file: {norm_name}"
                                )
                            data = extracted.read()
                            files_scanned += 1
                            for label, pat in SECRET_PATTERNS:
                                if pat.search(data):
                                    findings.append(f"layer[{idx}] {label} in {norm_name}")
            except LayerScanError:
                raise
            except (tarfile.TarError, EOFError, OSError) as exc:
                raise LayerScanError(f"Corrupt or unreadable layer[{idx}] ({layer_path}): {exc}") from exc

        if layers_scanned != len(layers):
            raise LayerScanError(
                f"Expected to scan {len(layers)} layers, scanned {layers_scanned}"
            )

        return ScanResult(
            layers_scanned=layers_scanned,
            files_scanned=files_scanned,
            oversized_skipped=oversized_skipped,
            findings=tuple(findings),
        )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python scripts/ci_docker_layer_scan.py <image:tag>", file=sys.stderr)
        return 2

    image_ref = argv[1]
    proc = subprocess.run(
        ["docker", "save", image_ref],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        print(f"LAYER_SCAN_ERROR: docker save failed for {image_ref}: {err}", file=sys.stderr)
        return 1

    try:
        result = scan_image_archive_bytes(proc.stdout)
    except LayerScanError as exc:
        print(f"LAYER_SCAN_ERROR: {exc}", file=sys.stderr)
        return 1

    if result.findings:
        for finding in result.findings:
            print(f"SECRET_SCAN_VIOLATION: {finding}", file=sys.stderr)
        return 1

    print(
        f"Layer scan passed: {result.layers_scanned} layers, "
        f"{result.files_scanned} scoped files checked "
        f"({result.oversized_skipped} oversized files skipped)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
