// UI for the offline Wary demo. All inference happens in wary.js, on this device.
(async function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const VIEW = {
    scam: { icon: "🚨", title: "Looks like a scam",
      advice: "Don't tap links, call numbers or share codes. Contact the company through its official app or a number you already trust." },
    suspicious: { icon: "⚠️", title: "Be careful",
      advice: "Some scam signs. Check with the sender through a channel you already trust before doing anything." },
    spam: { icon: "📢", title: "Probably spam",
      advice: "Looks like unwanted marketing. Safe to ignore, block or report as junk." },
    safe: { icon: "✅", title: "No scam signs found",
      advice: "Looks normal. Still: never share passwords or one-time codes, with anyone." },
  };

  let model;
  try {
    model = await WaryJS.loadEmbedded(window.WARY_MODEL_B64);
  } catch (e) {
    $("check").textContent = "Couldn't load the model";
    console.error(e);
    return;
  }
  $("meta").textContent = `${model.meta.name} v${model.meta.version}`;
  $("check").disabled = false;
  $("check").textContent = "Check message";

  function run() {
    const text = $("msg").value.trim();
    if (!text) return $("msg").focus(); // empty: nothing to check
    const res = model.predict(text, 4);
    const v = VIEW[res.label];
    const box = $("result");
    box.className = "result " + res.label;
    box.hidden = false;
    $("icon").textContent = v.icon;
    $("label").textContent = v.title;
    $("advice").textContent = v.advice;

    const bars = $("bars");
    bars.replaceChildren();
    for (const [k, p] of Object.entries(res.probs)) {
      const row = document.createElement("div");
      row.className = "bar";
      const name = document.createElement("span");
      name.textContent = k;
      const track = document.createElement("span");
      track.className = "track";
      const fill = document.createElement("span");
      fill.className = "fill " + k;
      fill.style.setProperty("--p", p.toFixed(4));
      track.append(fill);
      const val = document.createElement("span");
      val.textContent = Math.round(p * 100) + "%";
      row.append(name, track, val);
      bars.append(row);
    }

    const why = $("why");
    why.replaceChildren();
    for (const r of res.reasons) {
      const li = document.createElement("li");
      li.textContent = r; // textContent, never innerHTML: pasted text is untrusted
      why.append(li);
    }
    $("why-box").hidden = res.reasons.length === 0;
    $("notes").textContent = res.notes.join(" ");
    $("notes").hidden = res.notes.length === 0;
  }

  $("check").addEventListener("click", run);
  $("msg").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) run();
  });
  document.querySelectorAll("[data-sample]").forEach((b) =>
    b.addEventListener("click", () => { $("msg").value = b.dataset.sample; run(); }));
})();
