// A reserved box is not evidence that an image painted. Compare the
// delivered picture with the same pixels without that layer. Disjoint
// marks share one capture; a badge and its parent never do.
import { decodePng } from "./ui-pixels.mjs";

function layers(required) {
  const groups = [];
  const wanted = new Map(required.map((sel) => [document.querySelector(sel), sel]));
  const screen = "[data-frame], [data-mock], .phone, .device";
  for (const el of document.querySelectorAll("body *")) {
    if (required.length ? !wanted.has(el) : !el.hasAttribute("data-art") && !el.closest(screen)) continue;
    if (el.closest("defs, symbol, [hidden], [inert]")) continue;
    const style = getComputedStyle(el);
    if (!wanted.has(el) && !el.matches("[data-art],img,svg[role=img],svg[viewBox]") && style.maskImage === "none") continue;
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const r = el.getBoundingClientRect();
    if (!wanted.has(el) && el.matches("svg:not([role=img]):not([data-art])") && Math.min(r.width, r.height) < 20) continue;
    const x = Math.floor(r.left),
      y = Math.floor(r.top);
    const right = Math.ceil(r.right),
      bottom = Math.ceil(r.bottom);
    if (x < 0 || y < 0 || right > innerWidth || bottom > innerHeight || right - x < 2 || bottom - y < 2) continue;
    let clipped = false;
    for (let parent = el.parentElement; parent; parent = parent.parentElement) {
      const box = parent.getBoundingClientRect(),
        css = getComputedStyle(parent);
      if (
        (css.overflowY !== "visible" && (r.top < box.top || r.bottom > box.bottom)) ||
        (css.overflowX !== "visible" && (r.left < box.left || r.right > box.right))
      ) {
        clipped = true;
        break;
      }
    }
    if (clipped) continue;
    let group = groups.findIndex((g) => g.every((o) => o.right <= x || right <= o.x || o.bottom <= y || bottom <= o.y));
    if (group < 0) group = groups.push([]) - 1;
    const name =
      wanted.get(el) || el.dataset.art || el.id || el.getAttribute("aria-label") || el.getAttribute("alt") || el.localName;
    groups[group].push({ x, y, right, bottom, name });
    el.setAttribute("data-check-ui-layer", group);
  }
  return groups;
}

export async function artworkAudit(s, required = []) {
  const evaluate = async (expression) => {
    const reply = await s("Runtime.evaluate", { expression, returnByValue: true });
    if (reply.exceptionDetails)
      throw Error(`Artwork audit: ${reply.exceptionDetails.exception?.description || reply.exceptionDetails.text}`);
    return reply.result.value;
  };
  const groups = await evaluate(`(${layers.toString()})(${JSON.stringify(required)})`);
  const findings = required
    .filter((sel) => !groups.flat().some((g) => g.name === sel))
    .map((sel) => ({
      rule: "walk",
      text: `Cannot check paint: ${sel} is missing, clipped or outside the viewport.`,
      key: sel,
      where: "",
      y: 0,
    }));
  if (!groups.length) return findings;
  const capture = async () => decodePng(Buffer.from((await s("Page.captureScreenshot", { format: "png" })).data, "base64"));
  try {
    const original = await capture();
    for (const [index, group] of groups.entries()) {
      await evaluate(`(() => {
        const style = document.createElement('style');
        style.id = '__check_ui_layer';
        style.textContent = '[data-check-ui-layer="${index}"]{transition:none!important;opacity:0!important}';
        document.head.append(style);
      })()`);
      const bare = await capture();
      await evaluate(`document.getElementById('__check_ui_layer').remove()`);
      for (const { x, y, right, bottom, name } of group) {
        let changed = false;
        for (let j = y; !changed && j < bottom; j++)
          for (let i = x; i < right; i++) {
            const pos = j * original.w + i;
            if ([0, 1, 2].some((k) => Math.abs(original.px[pos * original.bpp + k] - bare.px[pos * bare.bpp + k]) > 4)) {
              changed = true;
              break;
            }
          }
        if (!changed)
          findings.push({
            rule: "artwork",
            text: `${required.length ? "No paint detected: covered or invisible " : ""}${name} paints no distinct pixels in its ${
              right - x
            } × ${bottom - y} box.`,
            key: `${name}|${x}|${y}`,
            where: "",
            y,
          });
      }
    }
  } finally {
    await evaluate(`document.getElementById('__check_ui_layer')?.remove();
      document.querySelectorAll('[data-check-ui-layer]').forEach(e => e.removeAttribute('data-check-ui-layer'))`);
  }
  return findings;
}
