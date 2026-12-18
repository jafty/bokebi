import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.document = {
  querySelectorAll: () => [{ dataset: { shareUrl: "https://bokebi.example/" }, querySelectorAll: () => [] }],
};
const { enhanceSharing } = await import("../static/js/bokebi.mjs");
delete globalThis.document;

function sharing(platform) {
  const button = () => ({
    hidden: true,
    addEventListener(event, callback) {
      assert.equal(event, "click");
      this.click = callback;
    },
  });
  const copy = button();
  const native = button();
  const copyStatus = {};
  const shareStatus = {};
  const message = {
    value: "Salut, on en parle ?",
    focus() { this.focused = true; },
    select() { this.selected = true; },
  };
  const group = (elements) => ({ querySelector: (key) => elements[key] });
  const root = {
    dataset: { shareUrl: "https://bokebi.example/" },
    querySelectorAll: () => [group({ "[data-copy]": copy, textarea: message, '[role="status"]': copyStatus })],
    querySelector: (key) => ({ "[data-native]": native, "[data-share-status]": shareStatus }[key]),
  };
  enhanceSharing(root, platform);
  return { copy, native, message, copyStatus, shareStatus };
}

test("la copie utilise le texte de la zone choisie", async () => {
  const texts = [];
  const { copy, message, copyStatus, native } = sharing({ clipboard: { writeText: (s) => texts.push(s) } });
  assert.equal(native.hidden, true);
  assert.equal(copy.hidden, false);
  assert.deepEqual(texts, []);
  await copy.click();
  assert.deepEqual(texts, [message.value + "\n\nhttps://bokebi.example/"]);
  assert.doesNotMatch(message.value, /https:\/\//);
  assert.equal(copyStatus.textContent, "Message copié.");
});

test("sans presse-papiers, on peut copier la sélection manuellement", async () => {
  const { copy, message, copyStatus } = sharing({});
  await copy.click();
  await copy.click();
  assert.equal(message.value, "Salut, on en parle ?\n\nhttps://bokebi.example/");
  assert.equal(message.focused, true);
  assert.equal(message.selected, true);
  assert.match(copyStatus.textContent, /manuellement/);
});

test("seuls le titre et le lien commun passent au partage natif", async () => {
  const calls = [];
  const { native, shareStatus } = sharing({ share: (data) => calls.push(data) });
  assert.equal(native.hidden, false);
  assert.deepEqual(calls, []);
  await native.click();
  assert.deepEqual(calls, [{ title: "Bokebi", url: "https://bokebi.example/" }]);
  assert.equal(shareStatus.textContent, "");
});

test("une annulation reste silencieuse, un échec propose la copie", async () => {
  let name = "NotAllowedError";
  const { native, shareStatus } = sharing({ share: () => Promise.reject({ name }) });
  await native.click();
  assert.match(shareStatus.textContent, /copier un message/);
  name = "AbortError";
  await native.click();
  assert.equal(shareStatus.textContent, "");
});
