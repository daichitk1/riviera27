#!/bin/sh
# web/ の中身(dev.html と package.json を除く)を gh-pages ブランチへ反映する。GitHub Pages はこのブランチを配る。
# 使い方: web/ の変更をコミットしてから  sh tools/publish_pages.sh
set -eu
cd "$(git rev-parse --show-toplevel)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"
git read-tree HEAD:web
git update-index --force-remove dev.html package.json
git update-index --add --cacheinfo "100644,$(git hash-object -w --stdin </dev/null),.nojekyll"
tree=$(git write-tree)
parent=""
if git fetch -q origin gh-pages 2>/dev/null; then
  parent=$(git rev-parse FETCH_HEAD)
  [ "$(git rev-parse "$parent^{tree}")" = "$tree" ] && { echo "公開ページは最新です"; exit 0; }
fi
commit=$(git commit-tree "$tree" ${parent:+-p "$parent"} -m "公開ページを更新 ($(git rev-parse --short HEAD))")
git push origin "$commit:refs/heads/gh-pages"
