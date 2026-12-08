const QUEUE_STORAGE_KEY = 'agrimind_offline_field_outbox_v1';

export function getQueuedCaptures() {
  try {
    const raw = window.localStorage.getItem(QUEUE_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveQueuedCaptures(items) {
  try {
    window.localStorage.setItem(QUEUE_STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Ignore quota or storage restriction failures cleanly
  }
}

export function generateOfflineClientId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `mob-${crypto.randomUUID()}`;
  }
  return `mob-${Date.now()}-${Math.floor(Math.random() * 100000)}`;
}

export function enqueueCapture(capture) {
  const current = getQueuedCaptures();
  const nextItem = {
    offline_client_id: capture.offline_client_id || generateOfflineClientId(),
    captured_at: capture.captured_at || new Date().toISOString(),
    ...capture,
  };
  const updated = [nextItem, ...current];
  saveQueuedCaptures(updated);
  return updated;
}

export function removeSyncedCaptures(syncedIds) {
  const idSet = new Set(syncedIds);
  const remaining = getQueuedCaptures().filter((item) => !idSet.has(item.offline_client_id));
  saveQueuedCaptures(remaining);
  return remaining;
}

export function clearOfflineQueue() {
  saveQueuedCaptures([]);
  return [];
}
