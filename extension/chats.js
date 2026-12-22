function refreshChats() {
  const list = document.querySelector('#pane-side');
  if (!list) return;
  const names = new Set();
  for (const badge of list.querySelectorAll('[aria-label],[data-icon="unread-count"]')) {
    const label = badge.getAttribute('aria-label') || '';
    if (!/mensage(?:m|ns) não lida|unread message|mensaje[s]? sin leer/i.test(label) && badge.dataset.icon !== 'unread-count') continue;
    const row = badge.closest('[role="row"],[role="listitem"]');
    const title = row?.querySelector('span[title][dir="auto"],span[title][dir="ltr"]')?.getAttribute('title')?.trim();
    if (title) names.add(title.slice(0,100));
  }
  chrome.runtime.sendMessage({names:[...names].slice(0,50)}).catch(()=>{});
}
refreshChats();
setInterval(refreshChats,3000);
