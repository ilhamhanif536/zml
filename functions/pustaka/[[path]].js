/**
 * Pages Function — menyajikan PDF dari R2 di path /pustaka/*
 * Binding R2 bernama PUSTAKA (lihat wrangler.toml).
 * Mendukung HTTP Range agar PDF besar bisa di-scroll tanpa unduh penuh.
 */
const MIME = {
  pdf: 'application/pdf',
  json: 'application/json; charset=utf-8',
  txt: 'text/plain; charset=utf-8',
  md: 'text/markdown; charset=utf-8',
};

function contentTypeFor(key) {
  const ext = (key.split('.').pop() || '').toLowerCase();
  return MIME[ext] || 'application/octet-stream';
}

export async function onRequestGet(context) {
  const { request, env, params } = context;

  if (!env.PUSTAKA) {
    return new Response('Binding R2 "PUSTAKA" belum dikonfigurasi.', { status: 500 });
  }

  const segs = params.path;
  const key = decodeURIComponent(Array.isArray(segs) ? segs.join('/') : (segs || ''));
  if (!key) return Response.redirect(new URL('/#pustaka', request.url).toString(), 302);

  // Akhiran "/" atau tanpa ekstensi -> tampilkan daftar isi folder sederhana
  const isDir = key.endsWith('/') || !/\.[a-z0-9]{1,5}$/i.test(key);
  if (isDir) {
    const prefix = key.endsWith('/') ? key : key + '/';
    const list = await env.PUSTAKA.list({ prefix, delimiter: '/' });
    const items = [
      ...list.delimitedPrefixes.map((p) => ({ name: p.slice(prefix.length), dir: true })),
      ...list.objects.map((o) => ({ name: o.key.slice(prefix.length), dir: false, size: o.size })),
    ].filter((i) => i.name);
    const rows = items
      .map((i) =>
        i.dir
          ? `<li>📁 <a href="/pustaka/${encodeURI(prefix + i.name)}">${i.name}/</a></li>`
          : `<li>📄 <a href="/pustaka/${encodeURI(prefix + i.name)}">${i.name}</a> <small>${(i.size / 1048576).toFixed(1)} MB</small></li>`
      )
      .join('');
    const html = `<!DOCTYPE html><meta charset="utf-8"><title>${prefix}</title>
<style>body{font-family:system-ui,sans-serif;background:#f5f3ee;color:#1f2d28;padding:28px;line-height:1.6}
a{color:#0f5d4a}h1{font-size:17px}ul{list-style:none;padding:0}li{padding:5px 0;border-bottom:1px solid #e6e1d6}
small{color:#8b958f}</style>
<h1>📂 /pustaka/${prefix}</h1><ul>${rows || '<li>Folder kosong.</li>'}</ul>
<p><a href="/">← kembali ke dashboard</a></p>`;
    return new Response(html, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=300' } });
  }

  const range = request.headers.get('range');
  const object = await env.PUSTAKA.get(key, range ? { range: request.headers } : undefined);
  if (!object) {
    return new Response('Berkas tidak ditemukan: ' + key, { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  }

  const headers = new Headers();
  object.writeHttpMetadata(headers);
  headers.set('content-type', contentTypeFor(key));
  headers.set('etag', object.httpEtag);
  headers.set('accept-ranges', 'bytes');
  headers.set('cache-control', 'public, max-age=31536000, immutable');
  headers.set('content-disposition', `inline; filename*=UTF-8''${encodeURIComponent(key.split('/').pop())}`);

  if (object.range) {
    const off = object.range.offset || 0;
    const len = object.range.length ?? (object.size - off);
    headers.set('content-range', `bytes ${off}-${off + len - 1}/${object.size}`);
    headers.set('content-length', String(len));
    return new Response(object.body, { status: 206, headers });
  }
  headers.set('content-length', String(object.size));
  return new Response(object.body, { status: 200, headers });
}

export async function onRequestHead(context) {
  const res = await onRequestGet(context);
  return new Response(null, { status: res.status, headers: res.headers });
}
