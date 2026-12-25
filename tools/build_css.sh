#!/usr/bin/env bash
# Build the site's Tailwind styles once, instead of in every visitor's browser.
#
#   tools/build_css.sh        needs Node; downloads Tailwind on first use
#
# Writes assets/tw.css (all pages) and assets/tw-prose.css (pages that also
# use the "prose" article styles). Run it after adding classes to a page that
# links to one of these files. New blog posts may keep the browser version
# (cdn.tailwindcss.com) and do not need this.
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
npm --prefix "$work" install --silent --no-audit --no-fund tailwindcss@3.4.17 @tailwindcss/typography@0.5.16 >/dev/null
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' > "$work/in.css"

build() { # build <output file> <plugin list>
  cat > "$work/config.cjs" <<CONFIG
module.exports = {
  content: ['./*.html', './{blog,car,es,go,links,practice-areas}/**/*.html', './assets/*.js'],
  plugins: [$2],
};
CONFIG
  "$work/node_modules/.bin/tailwindcss" -c "$work/config.cjs" -i "$work/in.css" -o "$1" --minify 2>/dev/null
}
build assets/tw.css ""
build assets/tw-prose.css "require('$work/node_modules/@tailwindcss/typography')"
ls -l assets/tw.css assets/tw-prose.css
