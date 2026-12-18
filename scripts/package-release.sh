#!/usr/bin/env bash
set -euo pipefail

if [[ $# -gt 0 ]]; then
  case "$1" in
    -h|--help)
      cat <<'EOF'
Usage: ./scripts/package-release.sh [--help]

Package a clean CINDERmVM source release (.tar.gz, .zip, and SHA256SUMS.txt)
under dist/, excluding local secrets, keys, runtime state, caches, and
generated evidence while preserving executable bits on repository scripts.
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      echo "Usage: ./scripts/package-release.sh [--help]" >&2
      exit 2
      ;;
  esac
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_DIR="${PROJECT_DIR}/dist"

mkdir -p "${OUTPUT_DIR}"

PACKAGE_NAME="CINDERmVM_source_release"
TMP_STAGE="$(mktemp -d /tmp/cindermote_pkg.XXXXXX)"
STAGE_DIR="${TMP_STAGE}/${PACKAGE_NAME}"

echo "=== Packaging CINDERmVM source release ==="

# Copy project files into temporary staging area
rsync -a \
  --exclude='.git' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='*.env' \
  --exclude='.observer_key' \
  --exclude='policy/agent-probe-quarantine.x25519.pub' \
  --exclude='.tainted_hosts' \
  --exclude='.decommissioned_hosts' \
  --exclude='gate/override.json' \
  --exclude='credentials*.json' \
  --exclude='secrets*.json' \
  --exclude='token*.json' \
  --exclude='*.key' \
  --exclude='*.pem' \
  --exclude='*.p12' \
  --exclude='*.pfx' \
  --exclude='*.jks' \
  --exclude='*.keystore' \
  --exclude='*.token' \
  --exclude='*.secret' \
  --exclude='/alerts' \
  --exclude='/quarantine' \
  --exclude='/receipts' \
  --exclude='/mf-run-*' \
  --exclude='/cf-run-*' \
  --exclude='*.sealed' \
  --exclude='*.db' \
  --exclude='*.db-wal' \
  --exclude='*.db-shm' \
  --exclude='*.sqlite' \
  --exclude='*.sqlite3' \
  --exclude='*.pcap' \
  --exclude='*.pcapng' \
  --exclude='__pycache__' \
  --exclude='.pytest_cache' \
  --exclude='*.pyc' \
  --exclude='*.pyo' \
  --exclude='*.pyd' \
  --exclude='*.egg-info' \
  --exclude='.cindermote/' \
  --exclude='policy/golden-snapshot.*' \
  --exclude='.venv' \
  --exclude='.ruff_cache' \
  --exclude='.mypy_cache' \
  --exclude='.coverage*' \
  --exclude='coverage.json' \
  --exclude='htmlcov' \
  --exclude='scratch' \
  --exclude='dist' \
  "${PROJECT_DIR}/" "${STAGE_DIR}/"

# Normalize permissions
find "${STAGE_DIR}" -type d -exec chmod 755 {} +
find "${STAGE_DIR}" -type f -exec chmod 644 {} +
for executable in \
  "${STAGE_DIR}/bin/cindermote" \
  "${STAGE_DIR}/mote/namespace_setup.sh" \
  "${STAGE_DIR}/guest/cindermote-init"; do
  if [[ -f "${executable}" ]]; then
    chmod 755 "${executable}"
  fi
done
if [[ -d "${STAGE_DIR}/scripts" ]]; then
  find "${STAGE_DIR}/scripts" -type f -name "*.sh" -exec chmod 755 {} +
  find "${STAGE_DIR}/scripts" -type f -name "*.py" -exec chmod 755 {} +
fi
if [[ -d "${STAGE_DIR}/tests/fixtures" ]]; then
  find "${STAGE_DIR}/tests/fixtures" -type f -name "*.py" -exec chmod 755 {} +
fi

TAR_PATH="${OUTPUT_DIR}/${PACKAGE_NAME}.tar.gz"
ZIP_PATH="${OUTPUT_DIR}/${PACKAGE_NAME}.zip"

(cd "${TMP_STAGE}" && tar -czf "${TAR_PATH}" "${PACKAGE_NAME}")
(cd "${TMP_STAGE}" && zip -q -r "${ZIP_PATH}" "${PACKAGE_NAME}")

rm -rf "${TMP_STAGE}"

# Compute SHA-256 checksums
SHA_FILE="${OUTPUT_DIR}/SHA256SUMS.txt"
(cd "${OUTPUT_DIR}" && sha256sum "${PACKAGE_NAME}.tar.gz" "${PACKAGE_NAME}.zip" > "${SHA_FILE}")

echo "Packaged clean release artifacts:"
echo "  - Tarball:  ${TAR_PATH}"
echo "  - Zip:      ${ZIP_PATH}"
echo "  - Checksum: ${SHA_FILE}"
