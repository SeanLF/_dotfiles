#!/usr/bin/env bash
# (Re)create Kamal's local buildx builder with a capped cache.
# Kamal only creates it when missing, so creating it first makes Kamal keep this one.
set -euo pipefail
name=kamal-local-docker-container
conf="$(cd "$(dirname "$0")/.." && pwd)/.config/buildkit/buildkitd.toml"
docker buildx rm "$name" 2>/dev/null || true
docker buildx create --name "$name" --driver docker-container --buildkitd-config "$conf"
docker buildx inspect "$name" --bootstrap | grep -A3 "GC Policy"
