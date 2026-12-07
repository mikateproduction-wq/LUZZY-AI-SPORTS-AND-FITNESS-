/**
 * File FIFO des dialogues in-app. Fonctions pures, sans React : le provider
 * n'affiche que la tête de file, et chaque réponse retire exactement son dialogue.
 */

export interface QueuedDialog {
  id: string;
}

export function enqueueDialog<T extends QueuedDialog>(queue: readonly T[], item: T): T[] {
  return [...queue, item];
}

export function currentDialog<T extends QueuedDialog>(queue: readonly T[]): T | null {
  return queue[0] ?? null;
}

export function dismissDialog<T extends QueuedDialog>(queue: readonly T[], id: string): T[] {
  return queue.filter((item) => item.id !== id);
}
