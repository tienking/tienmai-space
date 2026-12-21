import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "fs";

// App version (semver x.y.z from package.json) shown in the UI to confirm what is deployed.
// Bump it in every code commit: x = major change, y = new feature, z = fix / small tweak.
const { version } = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf-8"));
import { resolve } from "path";
import { rmSync } from "fs";
import { getSite } from "./sites.js";

const site = getSite(process.env.SITE || undefined);

const escapeHtml = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// Title, SEO and link-preview tags for the site being built (see sites.js).
function headTags() {
  const url = `https://${site.domain}/`;
  const tags = [
    `<title>${escapeHtml(site.title)}</title>`,
    `<meta name="description" content="${escapeHtml(site.description)}" />`,
    `<meta name="robots" content="index, follow" />`,
    `<link rel="canonical" href="${url}" />`,
    "",
    `<meta property="og:type" content="profile" />`,
    `<meta property="og:url" content="${url}" />`,
    `<meta property="og:title" content="${escapeHtml(site.title)}" />`,
    `<meta property="og:description" content="${escapeHtml(site.description)}" />`,
    site.image && `<meta property="og:image" content="${escapeHtml(site.image)}" />`,
    `<meta property="og:locale" content="en_US" />`,
    `<meta property="og:site_name" content="${escapeHtml(site.name)}" />`,
    "",
    `<meta name="twitter:card" content="${site.image ? "summary_large_image" : "summary"}" />`,
    `<meta name="twitter:title" content="${escapeHtml(site.title)}" />`,
    `<meta name="twitter:description" content="${escapeHtml(site.shortDescription)}" />`,
    site.image && `<meta name="twitter:image" content="${escapeHtml(site.image)}" />`,
  ];
  return tags.filter((t) => t !== null && t !== false).map((t) => (t ? `    ${t}` : "")).join("\n");
}

// Fills the per-site parts of the HTML pages and writes robots.txt / sitemap.xml for the domain.
function sitePlugin() {
  let outDir;
  return {
    name: "site",
    configResolved(config) { outDir = config.build.outDir; },
    transformIndexHtml(html) {
      return html
        .replace("    <!-- site:head (title, SEO and link-preview tags from sites.js) -->", headTags())
        .replaceAll("%SITE_NAME%", escapeHtml(site.name));
    },
    generateBundle() {
      const url = `https://${site.domain}/`;
      this.emitFile({ type: "asset", fileName: "robots.txt", source: `User-agent: *
Allow: /
Disallow: /admin

Sitemap: ${url}sitemap.xml
` });
      this.emitFile({
        type: "asset", fileName: "sitemap.xml",
        source: `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>${url}</loc>
    <changefreq>monthly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
`,
      });
    },
    closeBundle() {
      // public/profile.xml describes Tien Mai; other sites must not serve it.
      if (!site.profileXml) rmSync(resolve(__dirname, outDir, "profile.xml"), { force: true });
    },
  };
}

export default defineConfig({
  plugins: [react(), sitePlugin()],
  define: {
    __APP_VERSION__: JSON.stringify(version),
    __SITE_DOMAIN__: JSON.stringify(site.domain),
    __SITE_LIVE_APPS__: JSON.stringify(site.liveApps),
  },
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/webhook": "http://127.0.0.1:8000",
    },
  },
  build: {
    // tienmai.space builds to dist/, any other site to dist-<key>/ (SITE=<key> npm run build).
    outDir: site.key === "tienmai" ? "dist" : `dist-${site.key}`,
    // Skill icons stay separate files (loaded when shown), not inlined into the JS bundle.
    assetsInlineLimit: (file) => (file.split("\\").join("/").includes("/src/assets/icons/") ? false : undefined),
    rollupOptions: {
      input: {
        main:  resolve(__dirname, "index.html"),
        admin: resolve(__dirname, "admin.html"),
      },
    },
  },
});
