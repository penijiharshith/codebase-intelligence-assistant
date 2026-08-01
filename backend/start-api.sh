#!/bin/sh
set -eu

data_root=/data
chroma_path=${CHROMA_DB_PATH:-$data_root/chroma_db}
repos_path=${REPOS_DIR:-$data_root/repos}

mkdir -p "$chroma_path" "$repos_path"
chown -R app:app "$data_root"

exec setpriv --reuid=app --regid=app --init-groups "$@"
