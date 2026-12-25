#!/usr/bin/env bash
# Build the site's Tailwind styles once, instead of in every visitor's browser.
#
#   tools/build_css.sh        needs Node; downloads Tailwind on first use
#
# Writes assets/tw.css, then points every page at it. Run it after adding
# classes to a page that links to that file. New blog posts may keep the browser version
# (cdn.tailwindcss.com) and do not need this.
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
npm --prefix "$work" install --silent --no-audit --no-fund tailwindcss@3.4.17 >/dev/null
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' > "$work/in.css"

cat > "$work/config.cjs" <<CONFIG
module.exports = {
  content: ['./*.html', './{blog,car,es,go,links,practice-areas}/**/*.html', './assets/*.js'],
};
CONFIG
"$work/node_modules/.bin/tailwindcss" -c "$work/config.cjs" -i "$work/in.css" -o assets/tw.css --minify 2>/dev/null
ls -l assets/tw.css
python3 tools/use_built_css.py
