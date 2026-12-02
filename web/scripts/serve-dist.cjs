/**
 * A static server for a built folder, made to look like GitHub Pages for a measurement of the first view (web/scripts/first-view.cjs):
 * gzip on the text types, `Cache-Control: max-age=600`, no ETag, 404 for a missing file. Run by hand; it reads the folder it is given
 * and writes nothing.
 *
 *     node web/scripts/serve-dist.cjs <folder> <port>
 *
 * `.geojson` is sent as it is. Set GZ_GEOJSON=1 to compress it too (GitHub Pages was seen compressing it on 1 December 2026; a local
 * server that compresses it is the case to measure).
 */
const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
if (!process.argv[2] || !process.argv[3]) {
  console.error('usage: node serve-dist.cjs <folder> <port>');
  process.exit(2);
}
const root = path.resolve(process.argv[2]);
const port = Number(process.argv[3]);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.geojson': 'application/geo+json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.woff': 'font/woff', '.xml': 'application/xml; charset=utf-8', '.atom': 'application/atom+xml', '.webmanifest': 'application/manifest+json', '.txt': 'text/plain; charset=utf-8', '.pbf': 'application/x-protobuf' };
const GZ = new Set(['.html', '.js', '.css', '.json', '.svg', '.xml', '.atom', '.webmanifest', '.txt'].concat(process.env.GZ_GEOJSON ? ['.geojson'] : []));
const cache = new Map();
http.createServer((req, res) => {
  let p;
  try { p = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch (e) { res.writeHead(400); return res.end(); }
  let file = path.normalize(path.join(root, p));
  if (!file.startsWith(root)) { res.writeHead(403); return res.end(); }
  fs.stat(file, (err, st) => {
    if (!err && st.isDirectory()) file = path.join(file, 'index.html');
    fs.readFile(file, (e2, buf) => {
      if (e2) { res.writeHead(404, { 'Content-Type': 'text/plain' }); return res.end('404'); }
      const ext = path.extname(file).toLowerCase();
      const h = { 'Content-Type': TYPES[ext] || 'application/octet-stream', 'Cache-Control': 'max-age=600' };
      if (GZ.has(ext) && /gzip/.test(req.headers['accept-encoding'] || '')) {
        let z = cache.get(file);
        if (!z) { z = zlib.gzipSync(buf, { level: 6 }); cache.set(file, z); }
        h['Content-Encoding'] = 'gzip';
        h['Content-Length'] = z.length;
        res.writeHead(200, h);
        return res.end(req.method === 'HEAD' ? undefined : z);
      }
      h['Content-Length'] = buf.length;
      res.writeHead(200, h);
      res.end(req.method === 'HEAD' ? undefined : buf);
    });
  });
}).listen(port, '127.0.0.1', () => console.log('on ' + port));
