#!/usr/bin/env bash
set -euo pipefail
umask 077

image="$CI_REGISTRY_IMAGE/zjuical-web"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export DOCKER_CONFIG="$scratch"
auth=$(printf '%s:%s' "$CI_REGISTRY_USER" "$CI_REGISTRY_PASSWORD" | base64 | tr -d '\n')
printf '{"auths":{"%s":{"auth":"%s"}}}\n' "$CI_REGISTRY" "$auth" > "$DOCKER_CONFIG/config.json"

buildctl build --frontend dockerfile.v0 --local context=. --local dockerfile=. \
  --opt platform=linux/amd64 --opt "label:org.opencontainers.image.revision=$CI_COMMIT_SHA" \
  --opt attest:provenance=mode=min --metadata-file "$scratch/build.json" \
  --output "type=image,name=$image:sha-$CI_COMMIT_SHA,push=true,oci-mediatypes=true"

python3 - "$image" "$scratch/build.json" <<'PY'
import json
import re
import sys
from pathlib import Path

image, raw_file = sys.argv[1:]
raw = Path(raw_file).read_text(encoding="utf-8")
digest = json.loads(raw)["containerimage.digest"]
if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
    raise SystemExit("BuildKit did not publish an immutable image")
reference = f"{image}@{digest}"
Path("published-image.env").write_text(
    f"PUBLISHED_WEB_IMAGE={reference}\nPUBLISHED_WORKER_IMAGE={reference}\n", encoding="utf-8"
)
Path("build-metadata.json").write_text(raw, encoding="utf-8")
PY
