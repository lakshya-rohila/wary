export type Label = "safe" | "spam" | "suspicious" | "scam";
export interface Result {
  label: Label;
  probs: { safe: number; spam: number; scam: number };
  reasons: string[];
  notes: string[];
}
export declare class Wary {
  constructor(weights: object);
  predict(text: string, explain?: number): Result;
  predictProba(text: string): { safe: number; spam: number; scam: number };
  meta: { name: string; version: string; created: string };
  thresholds: { scam: number; suspicious: number };
}
/** Node/Deno/Bun: load the bundled model (cached). */
export declare function load(): Wary;
/** Node/Deno/Bun: classify one message with the bundled model. */
export declare function check(text: string): Result;
/** Browser: load from the base64 string in model.js (window.WARY_MODEL_B64). */
export declare function loadEmbedded(b64: string): Promise<Wary>;
/** Browser: load from gzip bytes (e.g. fetched wary-tiny.json.gz). */
export declare function loadFromGzip(bytes: ArrayBuffer | Uint8Array): Promise<Wary>;
export declare function normalize(text: string): string;
export declare function inputNotes(text: string): string[];
