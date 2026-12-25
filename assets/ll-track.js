/* ==========================================================================
   Lotter Law lead counter (ll-track.js)

   What it does: counts every tap on a call link, every tap on a text link and
   every sent form, and records WHICH PAGE it happened on. It changes nothing
   a visitor can see.

   Why it exists: the tag manager already counts call taps (click_to_call),
   but not texts, and it does not say where on the page a tap happened or which
   language was showing. Compare lead_call with click_to_call as a cross-check;
   never add the two together.

   Where the counts go:
     - Google Analytics 4, through the tag manager already on each page
     - Microsoft Clarity custom events, when Clarity is loaded

   Event names (use these three in every report):
     lead_call   a tap on a tel: link
     lead_text   a tap on an sms: link
     lead_form   a form that was accepted

   Privacy: names, phone numbers and messages are never sent. Only the page
   address, language, page type and position on the page.
   ========================================================================== */
(function () {
  'use strict';

  /** The site's Google Analytics property. Events must name it: pages get
      Analytics through the tag manager, which drops events with no address. */
  var ANALYTICS_ID = 'G-2MCJ8E0XS5';

  /** Sort a page into the groups used in the before/after report. */
  function pageType(path) {
    var p = path.replace(/^\/es\//, '/');
    if (p === '/' || p === '/index.html') return 'home';
    if (/^\/blog(\/|\.html)/.test(p)) return 'blog';
    if (p.indexOf('/practice-areas/') === 0) return 'practice';
    if (p.indexOf('/go/') === 0 || p.indexOf('/car/') === 0 || p.indexOf('/abogado-') === 0) return 'landing';
    return 'other';
  }

  /**
   * Record one lead event.
   * @param {string} name  lead_call, lead_text or lead_form
   * @param {string} place where on the page it happened, e.g. "first_screen"
   * @param {string} [lang] language in use, when it differs from the page
   */
  function track(name, place, lang) {
    var data = {
      page_path: location.pathname,
      page_type: pageType(location.pathname),
      page_lang: (lang || document.documentElement.lang || 'en').slice(0, 2),
      lead_place: place || 'page',
      send_to: ANALYTICS_ID
    };
    try {
      // This is what gtag('event', ...) does internally. Using it directly
      // works on tag-manager pages, where the gtag() helper is not defined.
      window.dataLayer = window.dataLayer || [];
      (function () { window.dataLayer.push(arguments); })('event', name, data);

      if (typeof window.clarity === 'function') {
        window.clarity('event', name);
        window.clarity('set', 'lead_page', data.page_path);
      }
    } catch (e) { /* Counting must never get in the way of a call. */ }
  }

  // The contact forms call this once the lead service has accepted a lead.
  window.llTrack = track;

  // One listener covers every call and text link, including any added later.
  // Capture phase: it still runs if another handler stops the event.
  document.addEventListener('click', function (event) {
    var link = event.target.closest && event.target.closest('a[href^="tel:"], a[href^="sms:"]');
    if (!link) return;
    var region = link.closest('[data-ll]');
    var place = region ? region.getAttribute('data-ll')
      : link.closest('header') ? 'header'
      : link.closest('.mobile-cta-bar, .fixed') ? 'sticky_bar'
      : link.closest('footer') ? 'footer' : 'page';
    var section = link.closest('[data-lang]');
    track(link.href.indexOf('sms:') === 0 ? 'lead_text' : 'lead_call', place,
      section && section.getAttribute('data-lang'));
  }, true);

  // Embedded Jotforms report a finished submission with a window message.
  window.addEventListener('message', function (event) {
    if (!/^https:\/\/([a-z0-9-]+\.)*jotform\.com$/.test(event.origin)) return;
    var action = event.data && event.data.action;
    if (action === 'submission-completed') track('lead_form', 'jotform');
  });
})();
