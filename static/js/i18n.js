/**
 * CyberResQ Multilingual Engine (i18n) - v3.0
 * Method: googtrans cookie + page reload (most reliable approach)
 *
 * How it works:
 *  1. User clicks the language button
 *  2. We set/clear the 'googtrans' cookie (Google Translate reads this on load)
 *  3. Page reloads → Google Translate auto-translates 100% of text
 *
 * Admin pages: button is hidden, no translation applied.
 */

// ─── Admin guard ──────────────────────────────────────────────────────────────
const ADMIN_PATHS = ['/admin-access/', '/admin/dashboard/', '/admin/crimes/', '/admin/chatbot/'];
const isAdminPage = ADMIN_PATHS.some(p => window.location.pathname.startsWith(p));

// ─── Apply lang-hi class to <body> immediately (before DOM paint) ──────────────
// This ensures CSS rules like body.lang-hi .hp-h1 take effect before rendering.
(function applyLangClass() {
  if (isAdminPage) return;
  const cookie = document.cookie.match(/(?:^|;\s*)googtrans=([^;]*)/);
  const isHindi = cookie && cookie[1].includes('/hi');
  if (isHindi) {
    // Add class immediately — documentElement is always available
    document.documentElement.classList.add('lang-hi');
    // Also apply to body once it exists
    if (document.body) {
      document.body.classList.add('lang-hi');
    } else {
      document.addEventListener('DOMContentLoaded', () => {
        document.body.classList.add('lang-hi');
      });
    }
  }
})();

// ─── Google Translate init callback ───────────────────────────────────────────
// Must be globally available for the GT script to call it
function googleTranslateElementInit() {
  new google.translate.TranslateElement({
    pageLanguage: 'en',
    includedLanguages: 'hi',
    autoDisplay: false,
    layout: google.translate.TranslateElement.InlineLayout.SIMPLE
  }, 'google_translate_element');

  // ── Aggressively kill the Google Translate banner after it's injected ──
  function killGTBar() {
    // Hide all possible GT containers
    const selectors = [
      '.goog-te-banner-frame', 
      'iframe.goog-te-banner-frame', 
      '.goog-te-gadget-simple',
      '.skiptranslate',
      '#goog-gt-tt'
    ];
    selectors.forEach(sel => {
      const els = document.querySelectorAll(sel);
      els.forEach(el => {
        el.style.setProperty('display', 'none', 'important');
        el.style.setProperty('visibility', 'hidden', 'important');
        el.style.setProperty('opacity', '0', 'important');
      });
    });

    // Reset layout shifts on BOTH html and body
    document.documentElement.style.setProperty('margin-top', '0', 'important');
    document.documentElement.style.setProperty('padding-top', '0', 'important');
    document.body.style.setProperty('top', '0', 'important');
    document.body.style.setProperty('margin-top', '0', 'important');
  }

  // Run immediately and keep watching for GT's lazy injection
  // We observe documentElement because GT sometimes injects sibling to body
  killGTBar();
  const observer = new MutationObserver(killGTBar);
  observer.observe(document.documentElement, { childList: true, subtree: true });

  // Multiple fallbacks for slow loading
  [500, 1000, 2000, 5000].forEach(ms => setTimeout(killGTBar, ms));
}

// ─── Cookie helpers ───────────────────────────────────────────────────────────
function setGoogTransCookie(langPair) {
  // langPair: '/en/hi' to translate, '' to clear
  const expires = langPair
    ? ''
    : '; expires=Thu, 01 Jan 1970 00:00:00 UTC';

  const value = langPair ? 'googtrans=' + langPair : 'googtrans=';
  document.cookie = value + expires + '; path=/';
  document.cookie = value + expires + '; domain=' + location.hostname + '; path=/';
}

function getGoogTransCookie() {
  const match = document.cookie.match(/(?:^|;\s*)googtrans=([^;]*)/);
  return match ? match[1] : '';
}

// ─── Core language functions ───────────────────────────────────────────────────
function getCurrentLang() {
  // Derive from cookie — single source of truth
  const cookie = getGoogTransCookie();
  return cookie.includes('/hi') ? 'hi' : 'en';
}

function updateLangButton() {
  const btnEn = document.getElementById('btn-lang-en');
  const btnHi = document.getElementById('btn-lang-hi');
  
  if (!btnEn || !btnHi) return;

  const lang = getCurrentLang();
  
  if (lang === 'hi') {
    btnHi.classList.add('active');
    btnEn.classList.remove('active');
  } else {
    btnEn.classList.add('active');
    btnHi.classList.remove('active');
  }
}

function toggleLanguage() {
  const current = getCurrentLang();
  const next = current === 'en' ? 'hi' : 'en';
  setLanguage(next);
}

function setLanguage(lang) {
  if (lang === 'hi') {
    setGoogTransCookie('/en/hi');
  } else {
    setGoogTransCookie('');
  }
  
  // Update UI and refresh
  updateLangButton();
  location.reload();
}

// ─── On DOM ready ─────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const floatingGroup = document.querySelector('.floating-actions-group');
  if (isAdminPage) {
    if (floatingGroup) floatingGroup.style.display = 'none';
    return;
  }
  updateLangButton();
});
