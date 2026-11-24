#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
exec bash "$ROOT_DIR/qa/linux/Install-LangSuite.sh" --surface-mode jdr "$@"
