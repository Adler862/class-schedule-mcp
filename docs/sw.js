/* 课表说 · Service Worker
 *
 * 目标只有两个：
 *   1. 让站点可安装（Chrome 要求有带 fetch 处理的 SW）
 *   2. 断网时也能打开——本页面本身就是单文件，缓存成本极低
 *
 * 缓存名带版本号。改完页面记得把 V 加一，否则用户手里永远是旧版：
 * install 里 skipWaiting、activate 里清旧缓存 + clients.claim，避免"改了看不到"。
 */

const V = 'kebiao-v1';
const ASSETS = [
  './',
  './index.html',
  './3d.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/maskable-512.png',
  './icons/apple-touch-icon.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(V)
      .then((c) => c.addAll(ASSETS))
      .catch(() => {})          // 少一个资源不该让整次安装失败
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== V).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.endsWith('/sw.js')) return;   // SW 自身不进缓存

  // 导航请求：先走网络拿新版，断网再回缓存
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((r) => {
          const cp = r.clone();
          caches.open(V).then((c) => c.put(req, cp));
          return r;
        })
        .catch(() => caches.match('./index.html'))
    );
    return;
  }

  // 静态资源：缓存优先
  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((r) => {
        const cp = r.clone();
        caches.open(V).then((c) => c.put(req, cp));
        return r;
      });
    })
  );
});
