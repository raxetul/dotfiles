/* project-browse front end. No build step, no external requests. */
(function () {
  "use strict";

  var state = { tab: "docs", tree: null, current: null, filter: "" };
  var nav = document.getElementById("nav");
  var content = document.getElementById("content");
  var crumb = document.getElementById("crumb");
  var filterBox = document.getElementById("filter");
  var mermaidSeq = 0;

  var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: dark ? "dark" : "default" });

  // ---- helpers --------------------------------------------------------
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text !== undefined) { node.textContent = text; }
    return node;
  }
  function dirOf(p) { var i = p.lastIndexOf("/"); return i < 0 ? "" : p.slice(0, i); }
  function normalize(p) {
    var out = [];
    p.split("/").forEach(function (seg) {
      if (seg === "" || seg === ".") { return; }
      if (seg === "..") { out.pop(); } else { out.push(seg); }
    });
    return out.join("/");
  }
  function slug(text) {
    return text.toLowerCase().trim().replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s/g, "-");
  }
  function viewHref(path, anchor) {
    return "#/" + path.split("/").map(encodeURIComponent).join("/") + (anchor ? "#" + anchor : "");
  }
  function isExternal(href) { return /^[a-z][a-z0-9+.-]*:/i.test(href) || href.indexOf("//") === 0; }

  // ---- markdown -------------------------------------------------------
  function renderMarkdown(text, filePath) {
    var base = dirOf(filePath);
    var used = {};
    var renderer = {
      // Raw HTML in Markdown is shown as text, never parsed.
      html: function (tok) { return escapeHtml(tok.text); },
      heading: function (tok) {
        var body = this.parser.parseInline(tok.tokens);
        var id = slug(tok.text), n = used[id] || 0;
        used[id] = n + 1;
        if (n) { id += "-" + n; }
        return "<h" + tok.depth + ' id="' + escapeHtml(id) + '">' + body + "</h" + tok.depth + ">\n";
      },
      link: function (tok) {
        var body = this.parser.parseInline(tok.tokens), href = tok.href || "";
        var title = tok.title ? ' title="' + escapeHtml(tok.title) + '"' : "";
        if (href.charAt(0) === "#") {
          return '<a href="' + viewHref(filePath, href.slice(1)) + '"' + title + ">" + body + "</a>";
        }
        if (isExternal(href)) {
          if (!/^(https?:|mailto:)/i.test(href)) { return body; }
          return '<a href="' + escapeHtml(href) + '"' + title + ' rel="noreferrer noopener" target="_blank">' +
            body + "</a>";
        }
        var parts = href.split("#"), target = decodeURIComponent(parts[0]);
        target = normalize(target.charAt(0) === "/" ? target : base + "/" + target);
        return '<a href="' + viewHref(target, parts[1]) + '"' + title + ">" + body + "</a>";
      },
      image: function (tok) {
        var src = tok.href || "";
        if (isExternal(src)) { return "<em>[external image blocked: " + escapeHtml(tok.text) + "]</em>"; }
        var rel = decodeURIComponent(src);
        var target = normalize(rel.charAt(0) === "/" ? rel : base + "/" + rel);
        return '<img src="/raw?path=' + encodeURIComponent(target) + '" alt="' + escapeHtml(tok.text) + '">';
      },
      code: function (tok) {
        if ((tok.lang || "").split(/\s/)[0] === "mermaid") {
          return '<div class="mermaid-src" data-src="' + escapeHtml(tok.text) + '"></div>';
        }
        return "<pre><code>" + escapeHtml(tok.text) + "</code></pre>\n";
      }
    };
    var m = new marked.Marked({ gfm: true });
    m.use({ renderer: renderer });
    return m.parse(text);
  }
  function escapeHtml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function renderMermaid() {
    content.querySelectorAll(".mermaid-src").forEach(function (box) {
      var src = box.getAttribute("data-src");
      var out = el("div", { "class": "mermaid-out" });
      box.replaceWith(out);
      mermaid.render("mmd" + (++mermaidSeq), src).then(function (res) {
        out.innerHTML = res.svg; // SVG produced by mermaid with securityLevel "strict"
      }, function (err) {
        out.className = "mermaid-err";
        out.textContent = "Mermaid error: " + (err && err.message ? err.message : err);
      });
    });
  }

  // ---- file view ------------------------------------------------------
  function showText(text) {
    var table = el("table", { "class": "lines" });
    var lines = text.split("\n");
    if (lines.length > 1 && lines[lines.length - 1] === "") { lines.pop(); }
    var frag = document.createDocumentFragment();
    lines.forEach(function (line, i) {
      var tr = el("tr");
      tr.appendChild(el("td", { "class": "n" }, String(i + 1)));
      tr.appendChild(el("td", { "class": "t" }, line));
      frag.appendChild(tr);
    });
    table.appendChild(frag);
    content.replaceChildren(table);
  }

  function scrollToAnchor(anchor) {
    if (!anchor) { document.getElementById("main").scrollTop = 0; return; }
    var target = document.getElementById(decodeURIComponent(anchor));
    if (target) { target.scrollIntoView(); }
  }

  function open(path, anchor) {
    if (state.current === path && anchor !== undefined) { scrollToAnchor(anchor); return; }
    state.current = path;
    crumb.textContent = path;
    markCurrent();
    fetch("/api/file?path=" + encodeURIComponent(path)).then(function (r) {
      if (!r.ok) { throw new Error(r.status === 403 ? "Access refused." : "File not found."); }
      return r.json();
    }).then(function (info) {
      if (state.current !== path) { return; }
      if (info.kind !== "text") {
        content.replaceChildren(el("div", { "class": "refused" }, "Not shown: " + info.reason + " (" + info.size +
          " bytes)."));
        return;
      }
      if (/\.(md|markdown)$/i.test(path)) {
        content.innerHTML = renderMarkdown(info.text, path); // raw HTML is escaped by the renderer above
        renderMermaid();
      } else {
        showText(info.text);
      }
      scrollToAnchor(anchor);
    }).catch(function (err) {
      content.replaceChildren(el("div", { "class": "refused" }, err.message));
    });
  }

  // ---- navigation tree ------------------------------------------------
  function buildTree(paths) {
    var root = { dirs: {}, files: [] };
    paths.forEach(function (p) {
      var node = root, segs = p.split("/"), name = segs.pop();
      segs.forEach(function (s) { node = node.dirs[s] || (node.dirs[s] = { dirs: {}, files: [] }); });
      node.files.push({ name: name, path: p });
    });
    return root;
  }
  function renderNode(node, parent, forceOpen) {
    Object.keys(node.dirs).sort().forEach(function (name) {
      var det = el("details");
      if (forceOpen) { det.open = true; }
      det.appendChild(el("summary", {}, name));
      renderNode(node.dirs[name], det, forceOpen);
      parent.appendChild(det);
    });
    node.files.forEach(function (f) {
      var a = el("a", { "class": "item", href: viewHref(f.path), title: f.path, "data-path": f.path }, f.name);
      parent.appendChild(a);
    });
  }
  function renderNav() {
    if (!state.tree) { return; }
    var q = state.filter.toLowerCase();
    var list = state.tab === "docs" ? state.tree.docs : state.tree.files;
    if (q) { list = list.filter(function (p) { return p.toLowerCase().indexOf(q) >= 0; }); }
    var frag = document.createDocumentFragment();
    if (state.tab === "docs") {
      // Docs are grouped by folder; the root-level files come first, folders are expanded.
      renderNode(buildTree(list), frag, true);
      var rootFiles = Array.prototype.filter.call(frag.children, function (n) { return n.tagName === "A"; });
      rootFiles.forEach(function (n) { frag.removeChild(n); frag.insertBefore(n, frag.firstChild); });
    } else {
      renderNode(buildTree(list), frag, !!q);
    }
    if (!list.length) { frag.appendChild(el("p", { "class": "muted" }, "Nothing found.")); }
    nav.replaceChildren(frag);
    markCurrent();
  }
  function markCurrent() {
    nav.querySelectorAll("a.item").forEach(function (a) {
      var cur = a.getAttribute("data-path") === state.current;
      a.classList.toggle("cur", cur);
      if (!cur) { return; }
      for (var d = a.parentNode; d && d !== nav; d = d.parentNode) {
        if (d.tagName === "DETAILS") { d.open = true; }
      }
    });
  }
  function setTab(tab) {
    state.tab = tab;
    ["docs", "files"].forEach(function (t) {
      document.getElementById("tab-" + t).setAttribute("aria-selected", String(t === tab));
    });
    renderNav();
  }

  // ---- routing --------------------------------------------------------
  function route() {
    var h = location.hash;
    if (h.indexOf("#/") !== 0) { return; }
    var rest = h.slice(2), i = rest.indexOf("#");
    var path = decodeURIComponent(i < 0 ? rest : rest.slice(0, i));
    open(path, i < 0 ? undefined : rest.slice(i + 1));
  }

  document.querySelectorAll("#tabs button").forEach(function (b) {
    b.addEventListener("click", function () { setTab(b.getAttribute("data-tab")); });
  });
  filterBox.addEventListener("input", function () { state.filter = filterBox.value; renderNav(); });
  window.addEventListener("hashchange", route);

  fetch("/api/tree").then(function (r) { return r.json(); }).then(function (tree) {
    state.tree = tree;
    document.getElementById("root-name").textContent = tree.root;
    document.title = tree.root + " — project-browse";
    renderNav();
    if (location.hash.indexOf("#/") === 0) {
      route();
    } else {
      var first = tree.docs.filter(function (p) { return /^readme/i.test(p); })[0] || tree.docs[0];
      if (first) { location.replace(viewHref(first)); }
    }
  });
})();
