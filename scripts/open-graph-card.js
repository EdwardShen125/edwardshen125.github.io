/* global hexo */

'use strict';

// Hexo's open_graph helper (the theme calls it with no options) hardcodes
// twitter:card=summary, so a 1200x630 cover renders as a small thumbnail on X.
// Re-register the helper on `ready` (after the theme's own helpers) and upgrade
// the card to summary_large_image only when the page actually emits a
// twitter:image; pages without an image keep the default card.
hexo.on('ready', () => {
  const openGraph = hexo.extend.helper.get('open_graph');
  if (typeof openGraph !== 'function') return;
  hexo.extend.helper.register('open_graph', function(options) {
    const out = openGraph.call(this, options);
    return out.includes('name="twitter:image"')
      ? out.replace('name="twitter:card" content="summary"', 'name="twitter:card" content="summary_large_image"')
      : out;
  });
});
