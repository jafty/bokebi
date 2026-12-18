export function enhanceSharing(root, platform) {
  const url = root.dataset.shareUrl;
  for (const group of root.querySelectorAll("[data-copy-group]")) {
    const button = group.querySelector("[data-copy]");
    const message = group.querySelector("textarea");
    const status = group.querySelector('[role="status"]');
    const text = message.value + "\n\n" + url;
    button.hidden = false;
    button.addEventListener("click", async () => {
      try {
        await platform.clipboard.writeText(text);
        status.textContent = "Message copié.";
      } catch {
        message.value = text;
        message.focus();
        message.select();
        status.textContent = "Le texte est sélectionné. Copie-le manuellement.";
      }
    });
  }

  if (typeof platform.share === "function") {
    const button = root.querySelector("[data-native]");
    const status = root.querySelector("[data-share-status]");
    button.hidden = false;
    button.addEventListener("click", async () => {
      status.textContent = "";
      try {
        await platform.share({ title: "Bokebi", url });
      } catch (error) {
        if (error.name !== "AbortError") {
          status.textContent = "Tu peux copier un message avec le lien.";
        }
      }
    });
  }
}

for (const root of document.querySelectorAll("[data-share-url]")) {
  enhanceSharing(root, navigator);
}
