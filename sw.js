// Service worker: keeps a copy of the app so it opens and works offline.
// Bump CACHE when the list below changes (for example a new Firebase version).
const CACHE = "hskvocab-v1";
const FIREBASE = "https://www.gstatic.com/firebasejs/12.19.0/";
const PRECACHE = [
  "./",
  "./index.html",
  "./hsk3_vocab.json",
  FIREBASE + "firebase-app.js",
  FIREBASE + "firebase-auth.js",
  FIREBASE + "firebase-firestore.js",
];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k.startsWith("hskvocab-") && k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network first: you get the latest page and word list when online, the saved copy when offline.
async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    const cached = await cache.match(request, { ignoreSearch: true });
    if (cached) return cached;
    throw err;
  }
}

// Cache first: Firebase SDK files are versioned in their URL and never change.
async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok) (await caches.open(CACHE)).put(request, response.clone());
  return response;
}

self.addEventListener("fetch", event => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.href.startsWith(FIREBASE)) {
    event.respondWith(cacheFirst(request));
  } else if (url.origin === self.location.origin) {
    event.respondWith(networkFirst(request));
  }
  // Everything else (Firestore and sign-in traffic) goes straight to the network.
});
