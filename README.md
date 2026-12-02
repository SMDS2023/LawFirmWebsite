# Lotter Law

Public website for The Law Office of Jeff Lotter, PLLC, an Orlando criminal defense and DUI firm. Live at [lotterlaw.com](https://lotterlaw.com).

**GitHub origin:** [SMDS2023/LawFirmWebsite](https://github.com/SMDS2023/LawFirmWebsite). Deploy branch is `master` (GitHub Pages). How to work in this repo, and where blog drafts live: [ORIGIN.md](ORIGIN.md).

## Styles: rebuild `assets/tailwind.css` when classes change

Pages no longer load the Tailwind CDN script. They load `assets/tailwind.css`, a compiled sheet that holds only the Tailwind classes the site uses. GitHub Pages has no build step, so the compiled file is committed.

If a page uses a Tailwind class that is not already somewhere on the site, the class has no effect until the sheet is rebuilt. Rebuild before opening a PR that adds a page or new classes:

```
npx tailwindcss@3.4.17 -c tailwind.config.js -i assets/tailwind.input.css -o assets/tailwind.css --minify
```

New pages need this line as the last element in `<head>`, in place of the CDN script:

```
<link rel="stylesheet" href="/assets/tailwind.css">
```
