# Vendored browser libraries

Both files were downloaded once from the public jsDelivr npm mirror and committed unchanged.
The page loads them from its own server. It makes no external network request at runtime.

| Name    | Version | File               | Source URL                                                          | License | Size (bytes) | SHA-256                                                            |
| ------- | ------- | ------------------ | ------------------------------------------------------------------- | ------- | ------------ | ------------------------------------------------------------------ |
| marked  | 18.4.1  | `marked.umd.js`    | https://cdn.jsdelivr.net/npm/marked@18.4.1/lib/marked.umd.js        | MIT     | 59748        | 37cbf86d5a315ddec5bfdbe48e4faa381d58f15bd1fc8d2b304d7dd72adff6bb   |
| mermaid | 12.4.1  | `mermaid.min.js`   | https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/mermaid.min.js     | MIT     | 5757583      | 9b5293fd4b93ee841010d1089147c585d2a29a7f9605070d2a0d8d3c32f90820   |

`marked.umd.js` is the upstream UMD build. The package ships no minified browser build.

To update: download the new pinned version, replace the file, and update this table in the same commit.
Verify with `sha256sum scripts/project-browse.d/static/vendor/*.js`.
