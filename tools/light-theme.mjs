#!/usr/bin/env node
/* Light theme generator for the hub pages.

   The hub pages are written dark. This script writes their light look: for every CSS rule that sets a colour
   (in the page's <style> blocks and in the local stylesheets it links), it adds a copy of the rule that only
   applies under html[data-ff-theme=light], with each colour moved to its light-theme value. The copies keep the
   order and the relative specificity of the originals, so the cascade stays the same, and the dark theme does
   not change at all. Colours written in style="" attributes get a CSS variable with the dark colour as the
   fallback, and the light value is set on :root[data-ff-theme=light].

   Nothing is filtered: pictures, emoji and canvases keep their own colours.

   The same script also writes the light look of the games, tools and educations front pages, which link the hub's
   ff-themes.css. It finds those repos as folders next to this one (../games, ../tools, ../educations).

   Run after changing a page's CSS:   node tools/light-theme.mjs            (all sites it can find)
                                      node tools/light-theme.mjs games      (one site)
   Check that the pages are up to date:   node tools/light-theme.mjs --check
*/
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
/* pages that get a generated light look */
export const PAGES = ['index.html', '404.html', 'community/index.html', 'earn/index.html', 'lounge/index.html', 'music/index.html',
  'patchnotes/index.html', 'profile/index.html', 'settings/index.html', 'log-in/index.html'];
/* each site: its address on frenchfries777.com, its folder, and its pages. The hub is this repo; the others sit next to it. */
export const SITES = {
  hub: { prefix: '/', dir: ROOT, pages: PAGES },
  games: { prefix: '/games/', dir: path.join(ROOT, '..', 'games'), pages: ['index.html', 'prototypes/index.html', 'gallery/index.html'] },
  tools: { prefix: '/tools/', dir: path.join(ROOT, '..', 'tools'), pages: ['index.html', 'ai-chat/index.html'] },
  educations: { prefix: '/educations/', dir: path.join(ROOT, '..', 'educations'), pages: ['index.html'] },
};
function siteFile(p) {      // a site-absolute path like /games/ff-cards.css -> the file in its repo folder, or null
  for (const k of ['games', 'tools', 'educations', 'hub']) {
    const s = SITES[k];
    if (p.startsWith(s.prefix)) return fs.existsSync(s.dir) ? path.join(s.dir, p.slice(s.prefix.length)) : null;
  }
  return null;
}

/* ---------- colours ---------- */
const NAMED = { white: [255, 255, 255], black: [0, 0, 0] };
function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
function parseColor(tok) {
  let m;
  const t = tok.toLowerCase();
  if ((m = /^#([0-9a-f]{3,8})$/.exec(t))) {
    let h = m[1];
    if (h.length === 3 || h.length === 4) h = h.split('').map(c => c + c).join('');
    if (h.length !== 6 && h.length !== 8) return null;
    const n = i => parseInt(h.slice(i, i + 2), 16);
    return { r: n(0), g: n(2), b: n(4), a: h.length === 8 ? n(6) / 255 : 1 };
  }
  if ((m = /^rgba?\(([^)]*)\)$/.exec(t))) {
    const parts = m[1].replace(/\//, ' / ').split(/[\s,]+/).filter(Boolean);
    const nums = []; let alpha = 1, slash = false;
    for (const p of parts) {
      if (p === '/') { slash = true; continue; }
      const v = p.endsWith('%') ? parseFloat(p) / 100 : parseFloat(p);
      if (Number.isNaN(v)) return null;
      if (slash || nums.length === 3) alpha = p.endsWith('%') ? parseFloat(p) / 100 : v;
      else nums.push(p.endsWith('%') ? v * 255 : v);
    }
    if (nums.length !== 3) return null;
    return { r: nums[0], g: nums[1], b: nums[2], a: alpha };
  }
  if (NAMED[t]) { const [r, g, b] = NAMED[t]; return { r, g, b, a: 1 }; }
  return null;
}
function hex2(n) { return Math.round(clamp(n, 0, 255)).toString(16).padStart(2, '0'); }
function fmtAlpha(a) { return String(Math.round(a * 1000) / 1000).replace(/^0\./, '.'); }
function formatColor(c) {
  if (c.a >= 0.999) return '#' + hex2(c.r) + hex2(c.g) + hex2(c.b);
  return `rgba(${Math.round(c.r)},${Math.round(c.g)},${Math.round(c.b)},${fmtAlpha(c.a)})`;
}
/* sRGB <-> OKLCH */
const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
const gam = v => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055);
function toOklch({ r, g, b }) {
  const R = lin(r), G = lin(g), B = lin(b);
  const l = Math.cbrt(0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B);
  const m = Math.cbrt(0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B);
  const s = Math.cbrt(0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B);
  const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  const A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
  const Bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
  return { L, C: Math.hypot(A, Bb), h: Math.atan2(Bb, A) };
}
function fromOklchRaw(L, C, h) {
  const A = C * Math.cos(h), B = C * Math.sin(h);
  const l = Math.pow(L + 0.3963377774 * A + 0.2158037573 * B, 3);
  const m = Math.pow(L - 0.1055613458 * A - 0.0638541728 * B, 3);
  const s = Math.pow(L - 0.0894841775 * A - 1.2914855480 * B, 3);
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s];
}
function fromOklch(L, C, h, a) {
  // keep the lightness and hue, lower the chroma until the colour fits in sRGB
  let lo = 0, hi = C, rgb = fromOklchRaw(L, C, h);
  const inGamut = v => v.every(x => x >= -1e-4 && x <= 1 + 1e-4);
  if (!inGamut(rgb)) {
    for (let i = 0; i < 24; i++) { const mid = (lo + hi) / 2; if (inGamut(fromOklchRaw(L, mid, h))) lo = mid; else hi = mid; }
    rgb = fromOklchRaw(L, lo, h);
  }
  return { r: gam(clamp(rgb[0], 0, 1)), g: gam(clamp(rgb[1], 0, 1)), b: gam(clamp(rgb[2], 0, 1)), a };
}

/* Lightness of a neutral colour in the light theme: page black -> white, dark panels -> near-white panels,
   dark lines -> light lines, grey text stays mid-grey, white text -> near-black. */
const CURVE = [[0, 1], [0.16, 0.985], [0.22, 0.965], [0.27, 0.93], [0.32, 0.89], [0.45, 0.76], [0.6, 0.6], [0.7, 0.49], [0.8, 0.38], [0.9, 0.27], [1, 0.19]];
function curve(L) {
  for (let i = 1; i < CURVE.length; i++) {
    const [x0, y0] = CURVE[i - 1], [x1, y1] = CURVE[i];
    if (L <= x1) return y0 + (y1 - y0) * (L - x0) / (x1 - x0);
  }
  return CURVE[CURVE.length - 1][1];
}
const NEUTRAL_C = 0.035;
export function isBright(c) { const o = toOklch(c); return o.C >= NEUTRAL_C && o.L >= 0.62 && c.a >= 0.5; }

/* hand-picked light values for the brand colours, so every page gets the same ones */
const FIXED = {
  fg: { 'ffd54a': '#9a7300', 'd9b45f': '#8f6a12', 'b8923a': '#8a6516', 'ffc93c': '#9a6f00', 'ffd36b': '#946e0c', 'f1c76a': '#8f6a12', 'ffb02e': '#9a5f00' },
  line: { 'ffd54a': '#c99a12', 'd9b45f': '#c49a3c', 'b8923a': '#b08a36', 'ffd36b': '#c99a12' },
};

/* role: 'bg' | 'fg' | 'line' | 'shadow' */
export function mapColor(c, role) {
  const key = (hex2(c.r) + hex2(c.g) + hex2(c.b));
  if (FIXED[role] && FIXED[role][key]) { const f = parseColor(FIXED[role][key]); return { ...f, a: c.a }; }
  const o = toOklch(c);
  const chroma = o.C >= NEUTRAL_C;
  if (role === 'shadow') {
    if (o.L < 0.4) return { ...c, a: c.a * 0.35 };                      // dark drop shadows: much lighter on a light page
    if (chroma) return { ...c, a: c.a * 0.7 };                           // coloured glows stay, a little softer
    return fromOklch(curve(o.L), o.C, o.h, c.a);
  }
  if (!chroma) {
    // a see-through dark layer (a veil over a picture, a glass panel) needs more cover once it turns light
    const a = role === 'bg' && o.L < 0.3 && c.a < 0.999 && c.a > 0 ? Math.min(1, 0.6 + 0.4 * c.a) : c.a;
    return fromOklch(curve(o.L), o.C, o.h, a);
  }
  if (role === 'bg') {
    if (o.L >= 0.62 || c.a < 0.5) return { ...c };                       // bright fills and light tints keep their colour
    return fromOklch(curve(o.L), Math.min(o.C * 0.7, 0.05), o.h, c.a);  // dark tinted surfaces -> light tinted surfaces
  }
  // text and lines
  if (o.L >= 0.62) {
    const target = role === 'line' ? 0.66 : 0.55;
    return fromOklch(target, Math.min(o.C * 1.05, 0.2), o.h, c.a);
  }
  if (o.L >= 0.4) return fromOklch(Math.min(o.L, 0.55), o.C, o.h, c.a);
  return fromOklch(curve(o.L), Math.min(o.C * 0.7, 0.05), o.h, c.a);
}

/* ---------- CSS reading ---------- */
const COLOR_RE = /#[0-9a-fA-F]{3,8}\b|rgba?\([^()]*\)|(?<![-\w])(?:white|black)(?![-\w])/g;
function mapValue(value, role, fixedFg) {
  // leave url(...) alone
  const parts = value.split(/(url\([^)]*\))/i);
  return parts.map(p => /^url\(/i.test(p) ? p : p.replace(COLOR_RE, tok => {
    const c = parseColor(tok); if (!c) return tok;
    if (fixedFg) return tok;
    return formatColor(mapColor(c, role));
  })).join('');
}
function roleOf(prop) {
  if (/^background/.test(prop)) return 'bg';
  if (prop === 'box-shadow' || prop === 'text-shadow' || prop === 'filter') return 'shadow';
  if (/^(border|outline|column-rule|text-decoration|text-underline)/.test(prop)) return 'line';
  if (prop === 'color' || prop === '-webkit-text-fill-color' || prop === 'caret-color' || prop === 'fill' || prop === 'stroke' || prop === 'accent-color' || prop === '-webkit-text-stroke' || prop === '-webkit-text-stroke-color') return 'fg';
  return null;
}
const COLOR_PROPS = p => roleOf(p) && !/^(border-(radius|width|style|collapse|spacing|image)|border-(top|right|bottom|left)-(width|style|.*-radius)|outline-(width|style|offset)|background-(size|position|repeat|attachment|origin|clip|blend-mode)|text-decoration-(line|style|thickness))/.test(p) && p !== 'filter';
function varRole(name, c) {
  const n = name.toLowerCase();
  if (/(line|border|bd|rule|sep)/.test(n)) return 'line';
  if (/(text|dim|muted|fg|ink-?t|label|copy)/.test(n)) return 'fg';
  if (/(bg|panel|surface|card|shade|veil|s\d|hov|other|back|fill|base|ink)/.test(n)) return 'bg';
  if (c) { const o = toOklch(c); if (o.C >= NEUTRAL_C && o.L >= 0.62) return 'accent'; return o.L < 0.5 ? 'bg' : 'fg'; }
  return 'fg';
}

function stripComments(css) { return css.replace(/\/\*[\s\S]*?\*\//g, ''); }
/* split by a delimiter at nesting depth 0 (outside () [] and strings) */
function splitTop(s, delim) {
  const out = []; let depth = 0, q = null, cur = '';
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { cur += ch; if (ch === '\\') { cur += s[++i] || ''; continue; } if (ch === q) q = null; continue; }
    if (ch === '"' || ch === "'") { q = ch; cur += ch; continue; }
    if (ch === '(' || ch === '[') depth++;
    if (ch === ')' || ch === ']') depth--;
    if (ch === delim && depth === 0) { out.push(cur); cur = ''; continue; }
    cur += ch;
  }
  out.push(cur);
  return out;
}
/* parse into a tree of {sel, decls} and {at, children} */
function parseCss(css) {
  css = stripComments(css);
  let i = 0;
  function block(nested) {
    const items = [];
    while (i < css.length) {
      // read prelude up to { or ; or }
      let start = i, depth = 0, q = null;
      while (i < css.length) {
        const ch = css[i];
        if (q) { if (ch === '\\') i++; else if (ch === q) q = null; i++; continue; }
        if (ch === '"' || ch === "'") { q = ch; i++; continue; }
        if (ch === '(' || ch === '[') depth++;
        else if (ch === ')' || ch === ']') depth--;
        else if (depth === 0 && (ch === '{' || (ch === ';' && css.slice(start, i).trim().startsWith('@')) || (ch === '}' && nested))) break;
        i++;
      }
      const prelude = css.slice(start, i).trim();
      const ch = css[i];
      if (ch === '}') { i++; return items; }
      if (ch === ';' || i >= css.length) { i++; continue; }            // @import / stray
      i++; // past {
      if (prelude.startsWith('@')) {
        if (/^@(media|supports|container|layer|document)\b/i.test(prelude)) items.push({ at: prelude, children: block(true) });
        else { skipBlock(); }                                          // @keyframes, @font-face, @page ...
      } else {
        // declarations up to matching }
        let s2 = i, d = 0, q2 = null;
        while (i < css.length) {
          const c2 = css[i];
          if (q2) { if (c2 === '\\') i++; else if (c2 === q2) q2 = null; i++; continue; }
          if (c2 === '"' || c2 === "'") { q2 = c2; i++; continue; }
          if (c2 === '{') d++;
          if (c2 === '}') { if (d === 0) break; d--; }
          i++;
        }
        if (!/[{};]/.test(prelude)) items.push({ sel: prelude, decls: css.slice(s2, i) });   // a broken selector is dropped, as browsers do
        i++;
      }
    }
    return items;
  }
  function skipBlock() {
    let d = 0;
    while (i < css.length) { const ch = css[i++]; if (ch === '{') d++; else if (ch === '}') { if (d === 0) return; d--; } }
  }
  return block(false);
}

/* ---------- twins ---------- */
const LIGHT = '[data-ff-theme=light]';
function lightSelector(sel) {
  const out = [];
  for (let s of splitTop(sel, ',')) {
    s = s.trim(); if (!s) continue;
    if (/data-ff-theme\s*=\s*["']?(dark|light|yellow|red|blue)/.test(s)) continue;     // already theme-specific
    if (/\[data-ff-theme\]/.test(s)) { out.push(s.replace(/\[data-ff-theme\]/, LIGHT)); continue; }
    if (/^html(?![-\w])/i.test(s)) { out.push(s.replace(/^html/i, 'html' + LIGHT)); continue; }
    if (/^:root/i.test(s)) { out.push(s.replace(/^:root/i, ':root' + LIGHT)); continue; }
    out.push(LIGHT + ' ' + s);
  }
  return out.join(',');
}
function parseDecls(text) {
  const out = [];
  for (const d of splitTop(text, ';')) {
    const k = d.indexOf(':'); if (k < 0) continue;
    const prop = d.slice(0, k).trim().toLowerCase(); let val = d.slice(k + 1).trim();
    if (!prop || !val) continue;
    let imp = false; if (/!\s*important\s*$/i.test(val)) { imp = true; val = val.replace(/!\s*important\s*$/i, '').trim(); }
    out.push({ prop, val, imp, raw: d.slice(0, k).trim() });
  }
  return out;
}

export class Gen {
  constructor() { this.darkVars = {}; this.accentVars = new Set(); }
  /* first pass: learn the dark values of custom properties */
  learn(items) {
    for (const it of items) {
      if (it.children) { this.learn(it.children); continue; }
      if (/data-ff-theme\s*=\s*["']?light/.test(it.sel)) continue;
      for (const d of parseDecls(it.decls)) {
        if (!d.prop.startsWith('--')) continue;
        const c = parseColor(d.val.trim());
        if (c) { this.darkVars[d.prop] = d.val.trim(); if (varRole(d.prop, c) === 'accent') this.accentVars.add(d.prop); }
      }
    }
  }
  /* replace var(--x) by its dark value (used for text that sits on a bright fill) */
  resolveVars(val) { return val.replace(/var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)/g, (m, n, fb) => this.darkVars[n] || fb || m); }
  declsTwin(decls) {
    const list = parseDecls(decls);
    const brightBg = list.some(d => roleOf(d.prop) === 'bg' && (
      (d.val.match(COLOR_RE) || []).some(t => { const c = parseColor(t); return c && isBright(c); }) ||
      [...this.accentVars].some(v => new RegExp('var\\(\\s*' + v + '\\s*[,)]').test(d.val))));
    const out = [];
    for (const d of list) {
      let v;
      if (d.prop.startsWith('--')) {
        const c = parseColor(d.val.trim());
        if (!c) continue;
        const role = varRole(d.prop, c);
        if (role === 'accent') {
          out.push(`${d.raw}:${formatColor(mapColor(c, 'fg'))}${d.imp ? '!important' : ''}`);
          out.push(`${d.raw}-fill:${formatColor(c)}${d.imp ? '!important' : ''}`);
          continue;
        }
        v = formatColor(mapColor(c, role));
      } else {
        if (!COLOR_PROPS(d.prop)) continue;
        const role = roleOf(d.prop);
        if (role === 'fg' && brightBg) v = this.resolveVars(d.val);                       // text on a bright fill keeps its dark-theme colour
        else {
          v = mapValue(d.val, role, false);
          if (role === 'bg') for (const a of this.accentVars) v = v.replace(new RegExp('var\\(\\s*' + a + '\\s*([,)])', 'g'), `var(${a}-fill$1`);
        }
      }
      const imp = d.imp ? '!important' : '';
      if (d.prop === 'background') {
        /* the shorthand would reset background-clip, -size and the rest, also when another rule set them (a gradient
           clipped to text then shows as a solid block). Write it as longhands when it is only colours and gradients. */
        const lh = this.bgLonghands(v);
        if (lh) { out.push(...lh.map(x => x + imp)); continue; }
        out.push(`${d.raw}:${v}${imp}`);
        for (const o of list) if (/^(-webkit-)?background-(clip|size|position|repeat|origin|attachment|blend-mode)/.test(o.prop)) out.push(`${o.raw}:${o.val}${o.imp ? '!important' : ''}`);
        continue;
      }
      out.push(`${d.raw}:${v}${imp}`);
    }
    return out.join(';');
  }
  bgLonghands(val) {
    const layers = splitTop(val, ',').map(x => x.trim()); if (!layers.length) return null;
    const GRAD = /^(repeating-)?(linear|radial|conic)-gradient\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)$/i;
    const isColor = t => !!parseColor(t) || /^(transparent|currentcolor)$/i.test(t) || (/^var\(\s*(--[\w-]+)/.test(t) && !!this.darkVars[/^var\(\s*(--[\w-]+)/.exec(t)[1]] && /^var\((?:[^()]|\([^()]*\))*\)$/.test(t));
    const imgs = []; let color = null;
    layers.forEach((l, i) => {
      if (GRAD.test(l)) { imgs.push(l); return; }
      if (i === layers.length - 1) {
        if (/^none$/i.test(l)) { imgs.push('none'); return; }
        if (isColor(l)) { color = l; return; }
        const parts = splitTop(l, ' ').map(x => x.trim()).filter(Boolean);
        if (parts.length === 2 && GRAD.test(parts[0]) && isColor(parts[1])) { imgs.push(parts[0]); color = parts[1]; return; }
        if (parts.length === 2 && GRAD.test(parts[1]) && isColor(parts[0])) { imgs.push(parts[1]); color = parts[0]; return; }
      }
      imgs.push(null);
    });
    if (imgs.includes(null)) return null;
    return [`background-image:${imgs.length ? imgs.join(',') : 'none'}`, `background-color:${color || 'transparent'}`];
  }
  twin(items) {
    let css = '';
    for (const it of items) {
      if (it.children) { const inner = this.twin(it.children); if (inner) css += `${it.at}{${inner}}`; continue; }
      const sel = lightSelector(it.sel); if (!sel) continue;
      const body = this.declsTwin(it.decls); if (!body) continue;
      css += `${sel}{${body}}\n`;
    }
    return css;
  }
}

/* ---------- pages ---------- */
const START = '<style id="ff-light-auto">', END = '</style><!--/ff-light-auto-->';
function stripGenerated(html) {
  const a = html.indexOf(START); if (a < 0) return html;
  const b = html.indexOf(END, a); return html.slice(0, a) + html.slice(b + END.length).replace(/^\n/, '');
}
const ATTR_RE = /(\sstyle=")([^"]*)(")/g;
function inlineVars(html, tokens) {
  // only in markup, not inside <script> or <style>
  return html.split(/(<script\b[\s\S]*?<\/script>|<style\b[\s\S]*?<\/style>)/i).map(part => {
    if (/^<(script|style)\b/i.test(part)) return part;
    return part.replace(ATTR_RE, (m, a, body, z) => {
      const list = parseDecls(body.replace(/var\(--ffl-[\w-]+,\s*((?:[^()]|\([^()]*\))*?)\)/g, '$1'));
      const brightBg = list.some(d => roleOf(d.prop) === 'bg' && (d.val.match(COLOR_RE) || []).some(t => { const c = parseColor(t); return c && isBright(c); }));
      const nb = splitTop(body, ';').map(seg => {
        const k = seg.indexOf(':'); if (k < 0) return seg;
        const prop = seg.slice(0, k).trim().toLowerCase();
        if (!COLOR_PROPS(prop)) return seg;
        const role = roleOf(prop);
        const val = seg.slice(k + 1).replace(/var\(--ffl-[\w-]+,\s*((?:[^()]|\([^()]*\))*?)\)/g, '$1');
        if (role === 'fg' && brightBg) return seg.slice(0, k + 1) + val;
        return seg.slice(0, k + 1) + val.split(/(url\([^)]*\))/i).map(p => /^url\(/i.test(p) ? p : p.replace(COLOR_RE, tok => {
          const c = parseColor(tok); if (!c) return tok;
          const light = formatColor(mapColor(c, role));
          if (light.toLowerCase() === formatColor(c).toLowerCase()) return tok;
          const name = `--ffl-${role}-${hex2(c.r)}${hex2(c.g)}${hex2(c.b)}${c.a < 0.999 ? hex2(c.a * 255) : ''}`;
          tokens[name] = light;
          return `var(${name},${tok})`;
        })).join('');
      }).join(';');
      return a + nb + z;
    });
  }).join('');
}
function localCss(html, file, site) {
  const out = [];
  const re = /<link\b[^>]*rel=["']?stylesheet[^>]*>/gi; let m;
  while ((m = re.exec(html))) {
    const href = (/href=["']([^"']+)["']/.exec(m[0]) || [])[1]; if (!href) continue;
    let p = href.split(/[?#]/)[0];
    if (/^https?:\/\//.test(p)) { if (!/^https?:\/\/(www\.)?frenchfries777\.com\//.test(p)) continue; p = p.replace(/^https?:\/\/[^/]+/, ''); }
    const abs = p.startsWith('/') ? siteFile(p) : path.join(site.dir, path.dirname(file), p);
    if (!abs || path.basename(abs) === 'ff-themes.css') continue;          // the shared light rules themselves
    if (fs.existsSync(abs)) out.push(fs.readFileSync(abs, 'utf8'));
  }
  return out;
}
export function buildPage(file, site = SITES.hub) {
  const abs = path.join(site.dir, file);
  const orig = fs.readFileSync(abs, 'utf8');
  let html = stripGenerated(orig);
  const sheets = localCss(html, file, site);
  const blocks = [];
  html.replace(/<style\b[^>]*>([\s\S]*?)<\/style>/gi, (m, css) => { blocks.push(css); return m; });
  const all = [...sheets, ...blocks].map(parseCss);
  const g = new Gen();
  all.forEach(t => g.learn(t));
  let css = all.map(t => g.twin(t)).join('');
  const tokens = {};
  html = inlineVars(html, tokens);
  const tk = Object.keys(tokens).sort().map(k => `${k}:${tokens[k]}`).join(';');
  if (tk) css = `:root${LIGHT}{${tk}}\n` + css;
  const block = `${START}/* generated by tools/light-theme.mjs from this page's dark CSS. Do not edit: change the dark CSS and run the script. */\n${css}${END}`;
  const at = html.search(/<\/head>/i);
  html = html.slice(0, at) + block + '\n' + html.slice(at);
  return { abs, orig, html };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const check = process.argv.includes('--check');
  const asked = process.argv.slice(2).filter(a => !a.startsWith('--'));
  let stale = 0;
  for (const name of asked.length ? asked : Object.keys(SITES)) {
    const site = SITES[name];
    if (!site) { console.log('unknown site: ' + name); process.exit(2); }
    if (!fs.existsSync(site.dir)) { console.log(`skipped ${name}: no folder at ${site.dir}`); continue; }
    for (const f of site.pages) {
      const { abs, orig, html } = buildPage(f, site);
      if (html === orig) continue;
      if (check) { console.log(`out of date: ${name}/${f}`); stale++; }
      else { fs.writeFileSync(abs, html); console.log(`updated ${name}/${f}`); }
    }
  }
  if (check && stale) { console.log('Run: node tools/light-theme.mjs'); process.exit(1); }
}
