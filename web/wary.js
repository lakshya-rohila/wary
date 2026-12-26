/*
 * wary.js: wary-tiny inference in plain JavaScript (browser + Node).
 *
 * A line-for-line mirror of src/wary/normalize.py, features.py, explain.py and
 * model.py. tests/test_js_parity.py checks both give the same scores.
 * No dependencies, no network: messages never leave the device.
 */
(function (root) {
  "use strict";

  // ---------- normalize.py ----------
  const SHORTENERS = new Set(["bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly",
    "rb.gy", "ow.ly", "shorturl.at", "tiny.cc", "t.ly", "s.id", "rebrand.ly", "bl.ink",
    "short.io", "buff.ly", "v.gd", "lnkd.in", "qrco.de"]);
  const ODD_TLDS = new Set(["top", "xyz", "info", "click", "live", "icu", "buzz", "shop",
    "online", "site", "cc", "ru", "cn", "tk", "ml", "ga", "cf", "gq", "vip", "work", "loan",
    "life", "link", "win", "bid", "rest", "cyou", "sbs", "cfd", "monster", "support", "help"]);
  const KNOWN_TLDS = new Set([...ODD_TLDS, "com", "net", "org", "co", "uk", "us", "ca", "au",
    "nz", "in", "io", "me", "ly", "gl", "gd", "de", "fr", "es", "it", "nl", "be", "ch", "se",
    "no", "ie", "sg", "my", "ph", "za", "ng", "ke", "pk", "gov", "edu", "biz", "app", "dev",
    "ai", "tv", "to", "at", "id", "ws", "mobi", "pro", "store", "page", "lt"]);

  const WS = "\\t\\n\\r\\f\\v \\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff";
  const URL_RE = new RegExp(
    "(?:https?://|www\\.)[^" + WS + "<>\"]+" +
    "|\\b[a-z0-9][a-z0-9-]*(?:\\.[a-z0-9-]+)*\\.[a-z]{2,10}(?:/[^" + WS + "<>\"]*)?", "g");
  const EMAIL_RE = /\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b/g;
  const MONEY_RE = new RegExp(
    "(?:[$£€₹¥₦]|\\b(?:usd|gbp|eur|inr|rs\\.?|aud|cad|ngn|a\\$|c\\$))[ \\t]?\\d[\\d,]*(?:\\.\\d+)?k?" +
    "|\\b\\d[\\d,]*(?:\\.\\d+)?[ \\t]?(?:dollars|pounds|euros|rupees|usd|gbp|eur|inr|bucks)\\b", "g");
  const PHONE_RE = /\+?\d[\d \t().-]{6,}\d/g;
  const CODE_RE = /\b\d{4,8}\b/g;
  const NUM_RE = /\b\d+\b/g;
  const SPACE_RE = new RegExp("[" + WS + "]+", "g");
  const HOST_RE = /^(?:https?:\/\/)?([^/?#:]+)/;
  const IP_RE = /^\d{1,3}(?:\.\d{1,3}){3}$/;
  const ALPHA_RE = /^[a-z]+$/;
  const DIGITS_RE = /^[0-9]+$/;
  const TRAIL_RE = /[.,!?;:)]+$/;
  const FILE_EXT_RE = /\.(?:jpg|jpeg|png|gif|pdf|doc|docx|txt|mp3|mp4)$/;

  function urlToken(m) {
    const url = m.replace(TRAIL_RE, "");
    const hm = HOST_RE.exec(url);
    let host = hm ? hm[1] : url;
    if (host.startsWith("www.")) host = host.slice(4);
    if (FILE_EXT_RE.test(host)) return m;
    const parts = host.split(".");
    const tld = parts[parts.length - 1];
    const isIp = IP_RE.test(host);
    if (!isIp && (parts.length < 2 || !ALPHA_RE.test(tld))) return m;
    const explicit = url.startsWith("http://") || url.startsWith("https://") || url.startsWith("www.");
    if (!explicit && !KNOWN_TLDS.has(tld)) return m;
    const out = ["<url>"];
    if (SHORTENERS.has(host)) out.push("<short_url>");
    if (isIp) out.push("<ip_url>");
    else if (ODD_TLDS.has(tld)) out.push("<odd_tld>");
    if (!isIp && (host.split("-").length - 1 >= 2 || parts.length >= 4)) out.push("<long_url>");
    const words = parts.slice(0, -1).flatMap((p) => p.split("-")).filter((w) => w && !DIGITS_RE.test(w));
    out.push(...words.slice(0, 4));
    return " " + out.join(" ") + " ";
  }

  function normalize(text) {
    let t = text.normalize("NFKC").toLowerCase();
    t = t.split("\ufffd").join(" ");
    t = t.replace(EMAIL_RE, " <email> ");
    t = t.replace(URL_RE, urlToken);
    t = t.replace(MONEY_RE, " <money> ");
    t = t.replace(PHONE_RE, " <phone> ");
    t = t.replace(CODE_RE, " <code> ");
    t = t.replace(NUM_RE, " <num> ");
    return t.replace(SPACE_RE, " ").trim();
  }

  // ---------- features.py ----------
  const DIM = 1 << 18;
  const CHAR_NGRAMS = [2, 3, 4, 5];
  const WORD_RE = /<[a-z_]+>|[a-z0-9']+/g;
  const ENC = new TextEncoder();

  function fnv1a(s) {
    let h = 0x811c9dc5;
    for (const b of ENC.encode(s)) {
      h ^= b;
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return h >>> 0;
  }

  function featureStrings(norm) {
    const feats = [];
    const words = norm.match(WORD_RE) || [];
    for (const w of words) feats.push("w:" + w);
    for (let i = 0; i + 1 < words.length; i++) feats.push("b:" + words[i] + " " + words[i + 1]);
    const chars = Array.from(" " + norm + " "); // code points, like Python str
    for (const n of CHAR_NGRAMS) {
      for (let i = 0; i + n <= chars.length; i++) feats.push("c:" + chars.slice(i, i + n).join(""));
    }
    return feats;
  }

  function vectorize(text) {
    const feats = featureStrings(normalize(text));
    const counts = new Map();
    for (const f of feats) {
      const k = fnv1a(f) % DIM;
      counts.set(k, (counts.get(k) || 0) + 1);
    }
    const vec = new Map();
    let sq = 0;
    for (const [k, c] of counts) {
      const v = 1 + Math.log(c);
      vec.set(k, v);
      sq += v * v;
    }
    const norm = Math.sqrt(sq) || 1;
    for (const [k, v] of vec) vec.set(k, v / norm);
    return { vec, feats };
  }

  // ---------- explain.py ----------
  const PLACEHOLDERS = {
    "<short_url>": "a shortened link (hides where it really goes)",
    "<odd_tld>": "a link with an unusual domain ending (.top, .xyz, .click…)",
    "<ip_url>": "a link to a raw IP address instead of a website name",
    "<long_url>": "a long, hyphenated lookalike link",
    "<url>": "a link", "<money>": "a money amount", "<phone>": "a phone number",
    "<code>": "a numeric code", "<email>": "an email address", "<num>": "a number",
  };
  const STOPWORDS = new Set(("a an the is are was were be been am i you your yours we our me my it its " +
    "this that these those to of in on at for from by with and or but if so as do does did " +
    "have has had will would can could just not no yes ok u ur hi hey hello pls please there " +
    "here he she they them his her their what when where who how all any some").split(" "));
  const SHORT = {
    "<short_url>": "[short link]", "<odd_tld>": "[odd link]", "<ip_url>": "[IP link]",
    "<long_url>": "[long link]", "<url>": "[link]", "<money>": "[amount]",
    "<phone>": "[phone]", "<code>": "[code]", "<email>": "[email]", "<num>": "[number]",
  };

  function describe(feature) {
    const i = feature.indexOf(":");
    const kind = feature.slice(0, i), body = feature.slice(i + 1);
    if (kind === "w") {
      if (STOPWORDS.has(body)) return null;
      return PLACEHOLDERS[body] || `the word "${body}"`;
    }
    if (kind === "b") {
      const words = body.split(" ");
      if (words.every((w) => w in SHORT || STOPWORDS.has(w))) return null;
      return 'the phrase "' + words.map((w) => SHORT[w] || w).join(" ") + '"';
    }
    return null;
  }

  // ---------- model.py ----------
  const MAX_CHARS = 5000;

  const ENGLISH_HINTS = new Set(("the to and a of you your is in it for on are this that be at with have me my we i " +
    "will can please now from by not if or our call get just pay account has been was do " +
    "an as so here click " +
    "u ur ok k im then go hi what whats when time send see got yes no all up out about like " +
    "know he she they them amt bal credit debit alert").split(" "));

  function inputNotes(text) {
    const notes = [];
    if (!text.trim()) return ["Empty message: there is nothing to check."];
    if (Array.from(text).length > MAX_CHARS) notes.push(`Very long text: Wary is built for short messages, so only the first ${MAX_CHARS.toLocaleString("en-US")} characters were checked.`);
    const letters = Array.from(text).filter((c) => /\p{L}/u.test(c));
    const nonAscii = letters.filter((c) => c.codePointAt(0) > 127).length;
    const words = text.toLowerCase().match(/[a-z]+/g) || [];
    const nonLatin = letters.length >= 10 && nonAscii / letters.length > 0.5;
    const noEnglish = words.length >= 8 && !words.some((w) => ENGLISH_HINTS.has(w));
    if (nonLatin || noEnglish) notes.push("This doesn't look like English. Wary v0.1 only understands English, so this result is not reliable.");
    return notes;
  }

  // Python slices strings by code point; do the same here.
  const cut = (text) => (text.length > MAX_CHARS ? Array.from(text).slice(0, MAX_CHARS).join("") : text);
  // Keep in sync with verdict() in src/wary/model.py.
  function verdict(probs, thresholds) {
    const top = Object.keys(probs).reduce((a, b) => (probs[b] > probs[a] ? b : a));
    if (top === "scam") return "scam";
    if (probs.scam >= thresholds.scam) return "suspicious";
    return top;
  }

  function softmax(labels, z) {
    const m = Math.max(...z);
    const e = z.map((v) => Math.exp(v - m));
    const s = e.reduce((a, b) => a + b, 0);
    const out = {};
    labels.forEach((l, i) => (out[l] = Math.round((e[i] / s) * 1e6) / 1e6));
    return out;
  }

  class Wary {
    constructor(m) {
      if (m.dim !== DIM) throw new Error(`weights dim ${m.dim} != ${DIM}`);
      this.meta = { name: m.name, version: m.version, created: m.created };
      this.labels = m.labels;
      this.bias = m.bias;
      this.thresholds = m.thresholds;
      const n = this.labels.length;
      this.weights = new Map();
      let pos = 0;
      m.idx.forEach((delta, i) => {
        pos += delta;
        const w = new Array(n);
        for (let k = 0; k < n; k++) w[k] = m.w[i * n + k] * m.scale[k];
        this.weights.set(pos, w);
      });
    }

    scores(text) {
      const { vec, feats } = vectorize(cut(text));
      const z = this.bias.slice();
      for (const [k, v] of vec) {
        const w = this.weights.get(k);
        if (w) for (let c = 0; c < z.length; c++) z[c] += v * w[c];
      }
      return { z, vec, feats };
    }

    predictProba(text) {
      return softmax(this.labels, this.scores(text).z);
    }

    predict(text, explain = 3) {
      const { z, vec, feats } = this.scores(text);
      const probs = softmax(this.labels, z);
      const label = verdict(probs, this.thresholds);
      const reasons = explain ? this.reasons(label, vec, feats, explain) : [];
      return { label, probs, reasons, notes: inputNotes(text) };
    }

    reasons(label, vec, feats, topK) {
      const target = label === "suspicious" ? "scam" : label;
      if (target === "safe") return [];
      const t = this.labels.indexOf(target);
      const scored = new Map();
      for (const f of new Set(feats)) {
        const k = fnv1a(f) % DIM;
        const w = this.weights.get(k);
        if (!w) continue;
        let others = -Infinity;
        for (let c = 0; c < w.length; c++) if (c !== t) others = Math.max(others, w[c]);
        const contrib = vec.get(k) * (w[t] - others);
        const text = describe(f);
        if (text && contrib > 0) scored.set(text, Math.max(scored.get(text) || 0, contrib));
      }
      return [...scored.entries()].sort((a, b) => b[1] - a[1]).slice(0, topK).map((e) => e[0]);
    }
  }

  /** Load a model from gzip bytes (Uint8Array/ArrayBuffer), in the browser. */
  async function loadFromGzip(bytes) {
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Wary(JSON.parse(await new Response(stream).text()));
  }

  /** Load from the base64 string embedded in model.js (works from file://, offline). */
  async function loadEmbedded(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return loadFromGzip(bytes);
  }

  const api = { inputNotes, normalize, featureStrings, fnv1a, vectorize, verdict, Wary, loadFromGzip, loadEmbedded, DIM };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.WaryJS = api;
})(typeof self !== "undefined" ? self : this);
