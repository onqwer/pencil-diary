// 예전 주소의 서비스워커: 스스로 해제하고 캐시를 지움
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('mindmap-')).map(k => caches.delete(k))))
    .then(() => self.registration.unregister()));
});
