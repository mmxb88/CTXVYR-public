'use strict';
// Language selection uses ordinary / and /en/ links and works without JavaScript.
for (const button of document.querySelectorAll('[data-copy]')) {
 button.addEventListener('click', async () => {
  const value = document.getElementById(button.dataset.copy);
  const status = document.getElementById('copy-status');
  if (!value || !status) return;
  const french = document.documentElement.lang === 'fr';
  try {
   await navigator.clipboard.writeText(value.textContent.trim());
   status.textContent = french ? 'Adresse MCP copiée.' : 'MCP URL copied.';
  } catch {
   status.textContent = french ? 'Copie indisponible. Sélectionnez et copiez l’adresse affichée.' : 'Copy unavailable. Select and copy the URL shown above.';
  }
 });
}
