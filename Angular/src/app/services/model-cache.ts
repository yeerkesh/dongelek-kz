/**
 * Keeps the 3D car model in the browser after the first visit.
 *
 * The first time, the .glb file is downloaded (with a progress readout) and saved
 * in the browser's Cache Storage. Next visits read it from there, so there is no
 * network request at all, even after the browser or the computer is restarted.
 * Inside one visit the same blob URL is reused, so going back to the home page is instant.
 *
 * When the model file changes, bump MODEL_VERSION: the old copy is deleted and the new one is downloaded once.
 */

const MODEL_VERSION = 'v3';
const CACHE_NAME = `dongelek-3d-${MODEL_VERSION}`;

/** model URL -> blob URL, for this visit */
const inMemory = new Map<string, Promise<string>>();

export function cachedModelUrl(url: string, onProgress: (share: number) => void = () => {}): Promise<string> {
  let result = inMemory.get(url);
  if (!result) {
    result = load(url, onProgress).catch(() => url);   // anything goes wrong -> plain URL, the browser loads it as before
    inMemory.set(url, result);
  }
  return result;
}

async function load(url: string, onProgress: (share: number) => void): Promise<string> {
  if (typeof caches === 'undefined') return url;      // very old browser or not https/localhost

  // remove copies of older model versions
  for (const name of await caches.keys()) {
    if (name.startsWith('dongelek-3d-') && name !== CACHE_NAME) await caches.delete(name);
  }

  const cache = await caches.open(CACHE_NAME);
  const saved = await cache.match(url);
  if (saved) {
    onProgress(1);
    return URL.createObjectURL(await saved.blob());
  }

  const response = await fetch(url);
  if (!response.ok || !response.body) throw new Error(`model download failed: ${response.status}`);

  // read the file piece by piece to show how much is downloaded
  const total = Number(response.headers.get('content-length')) || 0;
  const reader = response.body.getReader();
  const parts: Uint8Array[] = [];
  let received = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    received += value.length;
    if (total) onProgress(Math.min(received / total, 1));
  }

  const blob = new Blob(parts as BlobPart[], { type: 'model/gltf-binary' });
  await cache.put(url, new Response(blob, { headers: { 'Content-Type': 'model/gltf-binary' } }));
  onProgress(1);
  return URL.createObjectURL(blob);
}
