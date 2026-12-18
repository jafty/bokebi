export function enhanceSharing(root, platform) {
  for (const group of root.querySelectorAll("[data-copy-group]")) {
    const button = group.querySelector("[data-copy]");
    const message = group.querySelector("textarea");
    const status = group.querySelector('[role="status"]');
    button.hidden = false;
    button.addEventListener("click", async () => {
      try {
        await platform.clipboard.writeText(message.value);
        status.textContent = "Message copié.";
      } catch {
        message.focus();
        message.select();
        status.textContent = "Le texte est sélectionné. Copie-le manuellement.";
      }
    });
  }

  if (typeof platform.share === "function") {
    const group = root.querySelector("[data-share]");
    const button = group.querySelector("[data-native]");
    const status = group.querySelector('[role="status"]');
    button.hidden = false;
    button.addEventListener("click", async () => {
      status.textContent = "";
      try {
        await platform.share({ title: "Bokebi", url: group.querySelector("[data-home]").href });
      } catch (error) {
        if (error.name !== "AbortError") {
          status.textContent = "Le partage est indisponible. Tu peux copier le lien.";
        }
      }
    });
  }
}

enhanceSharing(document, navigator);
