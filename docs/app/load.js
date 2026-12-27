// Unpacks the gzipped blobs written by scripts/export_web.py
const T = { int8: Int8Array, uint8: Uint8Array, int16: Int16Array, uint16: Uint16Array, uint32: Uint32Array, float32: Float32Array, float16: Uint16Array };
export async function load(name, onBytes) {
  const res = await fetch(new URL(`../data/${name}.bin`, import.meta.url));
  if (!res.ok) throw new Error(`${name}: ${res.status}`);
  const rd = res.body.getReader(), parts = [];
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); onBytes?.(value.length); }
  let blob = new Blob(parts); const head = new Uint8Array(await blob.slice(0, 2).arrayBuffer());
  if (head[0] === 0x1f && head[1] === 0x8b) blob = await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).blob();
  const buf = await blob.arrayBuffer(), n = new Uint32Array(buf, 0, 1)[0];
  const h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
  h.get = ([type, off, count]) => new T[type](buf, 4 + n + off, count);
  return h;
}
