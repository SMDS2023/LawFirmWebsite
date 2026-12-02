// Builds assets/tailwind.css, the compiled replacement for the Tailwind CDN script.
// Default Tailwind 3.4 theme, no plugins: the same output the CDN produced in the browser.
// Rebuild after adding or changing classes on any page (see README.md).
module.exports = {
  content: ['./**/*.html', './assets/**/*.js', './blog/**/*.js'],
  theme: { extend: {} },
  plugins: [],
};
