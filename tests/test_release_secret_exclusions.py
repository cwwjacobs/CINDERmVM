"""Exercise release secret exclusions and executable modes using a synthetic tree."""

from __future__ import annotations

import os
import shlex
import shutil
import stat
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pytest


PROJECT_DIR = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_DIR / "scripts" / "package-release.sh"
PACKAGE_NAME = "CINDERmVM_source_release"
ENV_EXCLUSIONS = (
    "  --exclude='.env' \\\n",
    "  --exclude='.env.*' \\\n",
    "  --exclude='*.env' \\\n",
)
REQUIRED_SECRET_EXCLUSIONS = {
    "--exclude=.env",
    "--exclude=.env.*",
    "--exclude=*.env",
    "--exclude=policy/agent-probe-quarantine.x25519.pub",
    "--exclude=gate/override.json",
    "--exclude=*.key",
    "--exclude=*.pem",
    "--exclude=*.p12",
    "--exclude=*.pfx",
    "--exclude=*.jks",
    "--exclude=*.keystore",
    "--exclude=*.token",
    "--exclude=*.secret",
    "--exclude=*.sealed",
    "--exclude=credentials*.json",
    "--exclude=secrets*.json",
    "--exclude=token*.json",
    "--exclude=.cindermote/",
}
ENV_SECRET_PATHS = {
    ".env",
    ".env.local",
    "openai.env",
    "config/.env",
    "config/.env.production",
    "config/provider.env",
}
ADDITIONAL_SECRET_PATHS = {
    "policy/agent-probe-quarantine.x25519.pub",
    "gate/override.json",
    "private.key",
    "certs/client.pem",
    "certs/bundle.p12",
    "certs/bundle.pfx",
    "certs/store.jks",
    "certs/app.keystore",
    "auth.token",
    "api.secret",
    "evidence.sealed",
    "credentials.json",
    "credentials.prod.json",
    "secrets.json",
    "secrets.local.json",
    "token.json",
    "token.oauth.json",
    ".cindermote/local-state.json",
}
SECRET_PATHS = ENV_SECRET_PATHS | ADDITIONAL_SECRET_PATHS
SYNTHETIC_EXECUTABLES = (
    "bin/cindermote",
    "mote/namespace_setup.sh",
    "guest/cindermote-init",
    "scripts/helper.sh",
    "scripts/helper.py",
    "tests/fixtures/helper.py",
)


def _package_synthetic_project(
    tmp_path: Path, *, remove_env_exclusions: bool = False
) -> tuple[Path, dict[str, set[str]]]:
    required = ("bash", "rsync", "find", "chmod", "tar", "zip", "sha256sum")
    missing = [command for command in required if shutil.which(command) is None]
    if missing:
        pytest.skip("release packaging utilities unavailable: " + ", ".join(missing))

    project = tmp_path / "synthetic-project"
    (project / "scripts").mkdir(parents=True)
    (project / "tests" / "fixtures").mkdir(parents=True)
    (project / "src").mkdir()
    (project / "src" / "safe.py").write_text("SAFE_SOURCE = True\n", encoding="utf-8")
    for relative in SYNTHETIC_EXECUTABLES:
        exe = project / relative
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        exe.chmod(0o644)
    for relative in SECRET_PATHS:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("FAKE_CREDENTIAL=synthetic-test-only\n", encoding="utf-8")

    script_source = SCRIPT.read_text(encoding="utf-8")
    if remove_env_exclusions:
        for exclusion in ENV_EXCLUSIONS:
            assert exclusion in script_source
            script_source = script_source.replace(exclusion, "", 1)
    copied_script = project / "scripts" / SCRIPT.name
    copied_script.write_text(script_source, encoding="utf-8")
    result = subprocess.run(
        ["bash", str(copied_script)],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    with tarfile.open(project / "dist" / f"{PACKAGE_NAME}.tar.gz", "r:gz") as archive:
        tar_members = set(archive.getnames())
    with zipfile.ZipFile(project / "dist" / f"{PACKAGE_NAME}.zip") as archive:
        zip_members = set(archive.namelist())
    return project, {"tar": tar_members, "zip": zip_members}


def _assert_secret_exclusions(
    archives: dict[str, set[str]], paths: set[str] = SECRET_PATHS
) -> None:
    for kind, members in archives.items():
        assert f"{PACKAGE_NAME}/src/safe.py" in members
        leaked = {path for path in paths if f"{PACKAGE_NAME}/{path}" in members}
        assert not leaked, f"release archives contain {kind} secret paths: {sorted(leaked)}"


def test_release_rsync_arguments_explicitly_exclude_secret_files() -> None:
    lines = SCRIPT.read_text(encoding="utf-8").splitlines(keepends=True)
    start = next(index for index, line in enumerate(lines) if line.lstrip().startswith("rsync "))
    command_lines = []
    for line in lines[start:]:
        command_lines.append(line)
        if not line.rstrip().endswith("\\"):
            break
    arguments = shlex.split("".join(command_lines).replace("\\\n", ""), comments=True)
    assert arguments[0] == "rsync"
    missing = REQUIRED_SECRET_EXCLUSIONS - set(arguments[1:])
    assert not missing, f"missing rsync secret exclusions: {sorted(missing)}"


def test_release_archives_exclude_secret_and_key_files(tmp_path: Path) -> None:
    _project, archives = _package_synthetic_project(tmp_path)
    _assert_secret_exclusions(archives)


def test_release_secret_regression_detects_missing_exclusions(tmp_path: Path) -> None:
    _project, archives = _package_synthetic_project(tmp_path, remove_env_exclusions=True)
    for members in archives.values():
        assert {f"{PACKAGE_NAME}/{path}" for path in ENV_SECRET_PATHS} <= members
    with pytest.raises(AssertionError, match="release archives contain"):
        _assert_secret_exclusions(archives, ENV_SECRET_PATHS)


def test_release_archives_preserve_executable_bits(tmp_path: Path) -> None:
    project, _archives = _package_synthetic_project(tmp_path)
    with tarfile.open(project / "dist" / f"{PACKAGE_NAME}.tar.gz", "r:gz") as archive:
        for relative in SYNTHETIC_EXECUTABLES:
            member = archive.getmember(f"{PACKAGE_NAME}/{relative}")
            assert stat.S_IMODE(member.mode) == 0o755, (
                f"tar member {relative} mode is {stat.S_IMODE(member.mode):04o}, expected 0755"
            )
    with zipfile.ZipFile(project / "dist" / f"{PACKAGE_NAME}.zip") as archive:
        for relative in SYNTHETIC_EXECUTABLES:
            info = archive.getinfo(f"{PACKAGE_NAME}/{relative}")
            unix_mode = stat.S_IMODE(info.external_attr >> 16)
            assert unix_mode == 0o755, (
                f"zip member {relative} mode is {unix_mode:04o}, expected 0755"
            )


def test_repo_executables_have_execute_bit() -> None:
    scripts_dir = PROJECT_DIR / "scripts"
    script_files = sorted(
        list(scripts_dir.glob("*.sh")) + list(scripts_dir.glob("*.py"))
    )
    assert script_files, "expected scripts/*.{sh,py} files in repository"
    required_executables = [
        PROJECT_DIR / "bin" / "cindermote",
        PROJECT_DIR / "mote" / "namespace_setup.sh",
        PROJECT_DIR / "guest" / "cindermote-init",
        *script_files,
    ]
    non_executable = [
        str(path.relative_to(PROJECT_DIR))
        for path in required_executables
        if not os.access(path, os.X_OK)
    ]
    assert not non_executable, f"executables missing +x mode bit: {non_executable}"
