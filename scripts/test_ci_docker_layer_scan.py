"""Regression tests for scripts/ci_docker_layer_scan.py."""

from __future__ import annotations

import io
import json
import sys
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ci_docker_layer_scan import (  # noqa: E402
    MAX_CONTENT_SCAN_BYTES,
    LayerScanError,
    scan_image_archive_bytes,
)


def _build_layer_tar(
    files: dict[str, bytes],
    *,
    symlinks: dict[str, str] | None = None,
) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, content in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            tf.addfile(info, io.BytesIO(content))
        for link_name, target in (symlinks or {}).items():
            info = tarfile.TarInfo(name=link_name)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            tf.addfile(info)
    return buf.getvalue()


def _build_docker_save_archive(layers: list[dict[str, bytes]], *, symlinks: dict[str, str] | None = None) -> bytes:
    outer_buf = io.BytesIO()
    layer_names: list[str] = []
    with tarfile.open(fileobj=outer_buf, mode="w") as outer:
        for idx, layer_files in enumerate(layers):
            layer_name = f"layer_{idx}/layer.tar"
            layer_names.append(layer_name)
            layer_bytes = _build_layer_tar(
                layer_files,
                symlinks=symlinks if idx == 0 else None,
            )
            info = tarfile.TarInfo(name=layer_name)
            info.size = len(layer_bytes)
            outer.addfile(info, io.BytesIO(layer_bytes))

        manifest = json.dumps([{"Layers": layer_names}]).encode("utf-8")
        m_info = tarfile.TarInfo(name="manifest.json")
        m_info.size = len(manifest)
        outer.addfile(m_info, io.BytesIO(manifest))
    return outer_buf.getvalue()


class DockerLayerScannerTests(unittest.TestCase):
    def test_forbidden_files_fail(self) -> None:
        cases = [
            "app/.env",
            "app/.env.production",
            "app/private.pem",
            "root/id_rsa.key",
            "tmp/dev.sqlite3",
            "etc/ssl/private/server.key",
        ]
        for path in cases:
            with self.subTest(path=path):
                archive = _build_docker_save_archive([{path: b"placeholder=1"}])
                result = scan_image_archive_bytes(archive)
                self.assertTrue(result.findings, f"Expected failure for {path}")

    def test_legitimate_example_and_public_ca_pass(self) -> None:
        archive = _build_docker_save_archive(
            [
                {
                    "app/.env.example": b"SECRET_KEY=change-me-in-production\n",
                    "app/.env.staging.example": b"ENVIRONMENT=staging\n",
                    "etc/ssl/certs/public.pem": b"-----BEGIN CERTIFICATE-----\nMII...\n-----END CERTIFICATE-----\n",
                    "usr/local/lib/python3.14/site-packages/certifi/cacert.pem": (
                        b"-----BEGIN CERTIFICATE-----\nMII...\n-----END CERTIFICATE-----\n"
                    ),
                    "certifi/cacert.pem": b"-----BEGIN CERTIFICATE-----\nMII...\n-----END CERTIFICATE-----\n",
                    "app/core/config.py": b'    SECRET_KEY: str = "change-me-in-production"\n',
                    "app/core/database.py": b"expire_on_commit = False\nscore_recalculated = True\n",
                }
            ]
        )
        result = scan_image_archive_bytes(archive)
        self.assertEqual(result.findings, ())
        self.assertEqual(result.layers_scanned, 1)
        self.assertEqual(result.files_scanned, 7)

    def test_public_cert_directory_with_private_key_content_still_fails(self) -> None:
        for path in (
            "etc/ssl/certs/file.pem",
            "usr/share/ca-certificates/leaked.pem",
            "usr/local/lib/python3.14/site-packages/certifi/cacert.pem",
        ):
            with self.subTest(path=path):
                archive = _build_docker_save_archive(
                    [{path: b"-----BEGIN RSA PRIVATE KEY-----\nMII...\n-----END RSA PRIVATE KEY-----\n"}]
                )
                result = scan_image_archive_bytes(archive)
                self.assertTrue(
                    any("private_key_header" in f for f in result.findings),
                    f"Expected private_key_header finding for {path}, got {result.findings}",
                )

    def test_secret_content_patterns_fail(self) -> None:
        cases = [
            ("app/config.py", b'SECRET_KEY = "super-real-secret-value"\n', "hardcoded_secret_key"),
            ("app/db.txt", b"DATABASE_URL=postgresql://leadpilot:leadpilot_ci_password@localhost/db\n", "ci_db_password"),
            ("app/mail.txt", b"RESEND_API_KEY=re_1234567890abcdef\n", "resend_api_key"),
            ("app/mail_raw.txt", b"token = 're_1234567890abcdef1234'\n", "resend_api_key"),
            ("app/ssh.txt", b"-----BEGIN OPENSSH PRIVATE KEY-----\n...", "private_key_header"),
            ("app/ec.txt", b"-----BEGIN EC PRIVATE KEY-----\n...", "private_key_header"),
        ]
        for path, content, expected_label in cases:
            with self.subTest(path=path, expected_label=expected_label):
                archive = _build_docker_save_archive([{path: content}])
                result = scan_image_archive_bytes(archive)
                self.assertTrue(
                    any(expected_label in f for f in result.findings),
                    f"Expected {expected_label} in {result.findings}",
                )

    def test_deleted_file_in_lower_layer_still_detected(self) -> None:
        archive = _build_docker_save_archive(
            [
                {"app/.env": b"SECRET_KEY=leaked-in-lower-layer\n"},
                {"app/.wh..env": b""},
            ]
        )
        result = scan_image_archive_bytes(archive)
        self.assertEqual(result.layers_scanned, 2)
        self.assertTrue(any("layer[0]" in f and "app/.env" in f for f in result.findings))

    def test_unusual_paths_and_symlinks(self) -> None:
        archive = _build_docker_save_archive(
            [{"./app/../app/.env": b"X=1"}],
            symlinks={"app/link.pem": "/etc/ssl/certs/public.pem"},
        )
        result = scan_image_archive_bytes(archive)
        self.assertTrue(any("forbidden filename: app/.env" in f for f in result.findings))
        self.assertTrue(any("forbidden filename: app/link.pem" in f for f in result.findings))

    def test_oversized_file_skipped_for_content_but_counted(self) -> None:
        oversized = b"A" * (MAX_CONTENT_SCAN_BYTES + 1)
        archive = _build_docker_save_archive([{"app/large_asset.bin": oversized}])
        result = scan_image_archive_bytes(archive)
        self.assertEqual(result.findings, ())
        self.assertEqual(result.oversized_skipped, 1)

    def test_error_conditions_raise_explicit_layer_scan_error(self) -> None:
        with self.assertRaises(LayerScanError):
            scan_image_archive_bytes(b"")

        # Missing manifest.json
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            info = tarfile.TarInfo("other.txt")
            info.size = 2
            tf.addfile(info, io.BytesIO(b"hi"))
        with self.assertRaises(LayerScanError):
            scan_image_archive_bytes(buf.getvalue())

        # Malformed manifest.json
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            info = tarfile.TarInfo("manifest.json")
            info.size = 3
            tf.addfile(info, io.BytesIO(b"{bad"))
        with self.assertRaises(LayerScanError):
            scan_image_archive_bytes(buf.getvalue())

        # Missing layer blob
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            m = json.dumps([{"Layers": ["missing/layer.tar"]}]).encode("utf-8")
            info = tarfile.TarInfo("manifest.json")
            info.size = len(m)
            tf.addfile(info, io.BytesIO(m))
        with self.assertRaises(LayerScanError):
            scan_image_archive_bytes(buf.getvalue())

        # Corrupt layer tarball
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            bad_layer = b"not-a-valid-tar-archive"
            l_info = tarfile.TarInfo("layer_0/layer.tar")
            l_info.size = len(bad_layer)
            tf.addfile(l_info, io.BytesIO(bad_layer))
            m = json.dumps([{"Layers": ["layer_0/layer.tar"]}]).encode("utf-8")
            m_info = tarfile.TarInfo("manifest.json")
            m_info.size = len(m)
            tf.addfile(m_info, io.BytesIO(m))
        with self.assertRaises(LayerScanError):
            scan_image_archive_bytes(buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
