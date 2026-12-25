/* ==========================================================================
   Lotter Law contact panel (ll.js)

   Runs the call / text / short-form panel at the top of every page, plus the
   slim bar that appears on phones once the panel has scrolled away.

   The panel's HTML is already in each page (written by tools/ll_firstscreen.py),
   so calling and texting work even if this script never loads.

   A sent form goes to the firm's own lead service with:
     page        the page the visitor was on when they sent it
     landing_page the first page of their visit
     lang        the language the panel was showing
   ========================================================================== */
(function () {
  'use strict';

  var ENDPOINT = 'https://lotterlaw-leads.vercel.app/api/lead';
  var TIMEOUT_MS = 15000;

  // Messages that only appear after an action. Everything visible at first
  // is in the HTML, with its translation in a data-alt attribute.
  var SAY = {
    en: {
      name: 'Please enter your name.',
      phone: 'Please enter a 10-digit phone number.',
      sending: 'Sending…',
      thanks: 'Thank you. We have your number.',
      sooner: 'Need us sooner? Call or text ',
      failed: 'That did not go through. Please call or text ',
      call: 'Call', text: 'Text', form: 'Call me back', bar: 'Contact Lotter Law'
    },
    es: {
      name: 'Por favor escriba su nombre.',
      phone: 'Por favor escriba un número de teléfono de 10 dígitos.',
      sending: 'Enviando…',
      thanks: 'Gracias. Ya tenemos su número.',
      sooner: '¿Nos necesita antes? Llame o envíe un texto al ',
      failed: 'No se pudo enviar. Por favor llame o envíe un texto al ',
      call: 'Llamar', text: 'Texto', form: 'Que me llamen', bar: 'Comuníquese con Lotter Law'
    }
  };

  // ------------------------------------------------------------------ helpers

  /** Storage can throw in private windows. A lead must never depend on it. */
  function remember(key, value) {
    try {
      if (value && !sessionStorage.getItem(key)) sessionStorage.setItem(key, value);
      return sessionStorage.getItem(key) || '';
    } catch (e) { return value || ''; }
  }

  /** "+1 (407) 555-0100" and "407.555.0100" both become "4075550100". */
  function tenDigits(raw) {
    var digits = raw.replace(/\D/g, '');
    return digits.length === 11 && digits[0] === '1' ? digits.slice(1) : digits;
  }

  /** Where this visit came from. First value of the visit wins. */
  function attribution() {
    var params = new URLSearchParams(location.search);
    var out = {};
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function (key) {
      out[key] = remember(key, params.get(key)).slice(0, 200);
    });
    out.gclid = remember('gclid', params.get('gclid') || params.get('fbclid')).slice(0, 300);
    out.landing_page = remember('landing_page', location.pathname).slice(0, 500);
    out.referrer = document.referrer.slice(0, 500);
    out.user_agent = navigator.userAgent.slice(0, 512);
    return out;
  }

  // -------------------------------------------------------------------- panel

  function setUp(panel) {
    var form = panel.querySelector('form');
    var note = panel.querySelector('.ll-note');
    var button = form.querySelector('button[type="submit"]');

    function lang() { return panel.getAttribute('data-lang') === 'es' ? 'es' : 'en'; }

    /** Show a message with a tappable phone number at the end. */
    function sayWithNumber(text) {
      // The inline form has no call button of its own: use the top panel's.
      var call = panel.querySelector('.ll-call') || document.querySelector('.ll .ll-call');
      note.textContent = text;
      var link = document.createElement('a');
      link.href = call.getAttribute('href');
      link.textContent = link.href.replace('tel:', '');
      note.appendChild(link);
      note.appendChild(document.createTextNode('.'));
    }

    /** Mark one field wrong and take the visitor to it. */
    function complain(field, message) {
      field.setAttribute('aria-invalid', 'true');
      note.textContent = message;
      note.className = 'll-note ll-bad';
      field.focus();
    }

    // Swap every visible string, number and link with its translation.
    var toggle = panel.querySelector('.ll-lang');
    if (toggle) {
      toggle.hidden = false;
      toggle.addEventListener('click', function () {
        panel.querySelectorAll('[data-alt]').forEach(function (el) {
          var shown = el.textContent;
          el.textContent = el.getAttribute('data-alt');
          el.setAttribute('data-alt', shown);
        });
        panel.querySelectorAll('[data-alt-href]').forEach(function (el) {
          var href = el.getAttribute('href');
          el.setAttribute('href', el.getAttribute('data-alt-href'));
          el.setAttribute('data-alt-href', href);
        });
        var next = lang() === 'es' ? 'en' : 'es';
        panel.setAttribute('data-lang', next);
        panel.setAttribute('lang', next);
        toggle.setAttribute('lang', next === 'es' ? 'en' : 'es');
        note.textContent = '';
        note.className = 'll-note';
        document.dispatchEvent(new CustomEvent('ll:lang'));
      });
    }

    form.addEventListener('input', function (event) {
      event.target.removeAttribute('aria-invalid');
    });

    form.addEventListener('submit', function (event) {
      event.preventDefault();
      // One lead per visit to the form, however many times Send is tapped.
      if (button.disabled || form.classList.contains('ll-sent')) return;

      var say = SAY[lang()];
      var name = form.elements.name.value.trim();
      var phone = tenDigits(form.elements.phone.value);
      if (name.length < 2) return complain(form.elements.name, say.name);
      if (phone.length !== 10) return complain(form.elements.phone, say.phone);

      var lead = attribution();
      lead.form = 'quick';
      lead.name = name.slice(0, 120);
      lead.phone = phone;
      lead.caseType = panel.getAttribute('data-case');
      lead.smsConsent = form.elements.sms.checked;
      lead.website = form.elements.website.value;        // trap for bots
      lead.page = location.pathname.slice(0, 500);
      lead.lang = lang();

      var label = button.textContent;
      button.disabled = true;
      button.textContent = say.sending;
      note.className = 'll-note';
      note.textContent = '';

      send(lead).then(function () {
        form.classList.add('ll-sent');                   // hides the fields
        note.className = 'll-note ll-good';
        sayWithNumber(say.thanks + ' ' + say.sooner);
        if (window.llTrack) window.llTrack('lead_form', panel.getAttribute('data-ll'), lead.lang);
      }).catch(function () {
        note.className = 'll-note ll-bad';
        sayWithNumber(say.failed);
      }).then(function () {
        button.disabled = false;
        button.textContent = label;
        note.focus();
      });
    });
  }

  /** Deliver one lead. Resolves only when the service says it was accepted. */
  function send(lead) {
    // The private review copy sets LL_DEMO so trying a form sends nothing.
    if (window.LL_DEMO) return new Promise(function (ok) { setTimeout(ok, 500); });

    var stop = new AbortController();
    var timer = setTimeout(function () { stop.abort(); }, TIMEOUT_MS);
    return fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(lead),
      signal: stop.signal
    }).then(function (response) {
      return response.json().then(function (result) {
        if (!response.ok || !result.ok) throw new Error('Lead not accepted');
      });
    }).finally(function () { clearTimeout(timer); });
  }

  // ---------------------------------------------------------------- phone bar

  /** Call / Text / Form bar, shown on phones when the top panel is off screen. */
  function addBar(panel) {
    if (!('IntersectionObserver' in window)) return;
    var bar = document.createElement('div');
    bar.className = 'll-bar';
    bar.setAttribute('data-ll', 'phone_bar');
    bar.setAttribute('role', 'region');

    function link(className) {
      var a = document.createElement('a');
      a.className = className;
      bar.appendChild(a);
      return a;
    }
    var call = link('ll-bar-call'), text = link('ll-bar-text'), form = link('ll-bar-form');

    // Follow the panel, so the bar always matches its language and numbers.
    function sync() {
      var lang = panel.getAttribute('data-lang'), say = SAY[lang];
      bar.setAttribute('data-lang', lang);
      bar.setAttribute('lang', lang);
      bar.setAttribute('aria-label', say.bar);
      call.href = panel.querySelector('.ll-call').getAttribute('href');
      text.href = panel.querySelector('.ll-text').getAttribute('href');
      form.href = '#' + panel.id;
      call.textContent = say.call;
      text.textContent = say.text;
      form.textContent = say.form;
    }
    sync();
    document.addEventListener('ll:lang', sync);

    form.addEventListener('click', function (event) {
      event.preventDefault();
      panel.scrollIntoView({ block: 'center' });
      var field = panel.querySelector('input[name="name"]');
      if (field) field.focus({ preventScroll: true });
    });

    document.body.appendChild(bar);
    // Every contact panel hides the bar while it is on screen.
    var visible = new Set();
    var watch = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        visible[entry.isIntersecting ? 'add' : 'delete'](entry.target);
      });
      bar.classList.toggle('ll-on', visible.size === 0);
    });
    document.querySelectorAll('.ll').forEach(function (el) { watch.observe(el); });
  }

  /** Name the page in any older text link, so every text can be traced too. */
  function labelTextLinks(panel) {
    var query = (panel.querySelector('.ll-text').getAttribute('href').split('?')[1]) || '';
    document.querySelectorAll('a[href^="sms:"]').forEach(function (a) {
      var href = a.getAttribute('href');
      if (query && href.indexOf('?') < 0) a.setAttribute('href', href + '?' + query);
    });
  }

  var panels = document.querySelectorAll('.ll');
  if (!panels.length) return;
  attribution();                     // save the landing page before anyone leaves it
  panels.forEach(setUp);
  labelTextLinks(panels[0]);
  addBar(panels[0]);
})();
