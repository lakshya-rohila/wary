// Helper for test_js_parity.py: reads JSON texts on stdin, prints JS results.
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const W = require(path.join(__dirname, "..", "web", "wary.js"));

const texts = JSON.parse(fs.readFileSync(0, "utf8"));
const gz = fs.readFileSync(path.join(__dirname, "..", "src", "wary", "weights", "wary-tiny.json.gz"));
const model = new W.Wary(JSON.parse(zlib.gunzipSync(gz).toString("utf8")));
const out = texts.map((t) => ({
  norm: W.normalize(t),
  hashes: W.featureStrings(W.normalize(t)).slice(0, 50).map(W.fnv1a),
  z: model.scores(t).z,
  label: model.predict(t).label,
}));
process.stdout.write(JSON.stringify(out));
