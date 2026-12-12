// Fallback for read-only YAML resources. Wait for HA's custom element registry.
(async () => {
  await customElements.whenDefined('home-assistant');
  const url = new URL('./cards.js', import.meta.url);
  url.search = new URL(import.meta.url).search;
  await import(url.href);
})().catch(error => console.error('FindMy Live: dashboard cards could not be loaded', error));
