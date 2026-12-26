// Node / Deno / Bun entry: loads the bundled wary-tiny weights synchronously.
//   const { load } = require("wary-scam-detector");
//   const wary = load();
//   wary.predict("Your parcel is held, pay £1.45 at royalmail-fee.top");
"use strict";
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const W = require("./wary.js");

let cached = null;

function load() {
  if (!cached) {
    const src = fs.readFileSync(path.join(__dirname, "model.js"), "utf8");
    const b64 = src.slice(src.indexOf('"') + 1, src.lastIndexOf('"'));
    const json = zlib.gunzipSync(Buffer.from(b64, "base64")).toString("utf8");
    cached = new W.Wary(JSON.parse(json));
  }
  return cached;
}

function check(text) {
  return load().predict(text);
}

module.exports = { ...W, load, check };
