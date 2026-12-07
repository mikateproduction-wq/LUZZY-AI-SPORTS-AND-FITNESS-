import { describe, expect, test } from 'bun:test';

import { currentDialog, dismissDialog, enqueueDialog } from './dialogQueue';

type Item = { id: string };

describe('file de dialogues', () => {
  test('la file est FIFO : le premier dialogue ajouté est affiché en premier', () => {
    let queue: Item[] = [];
    queue = enqueueDialog(queue, { id: 'a' });
    queue = enqueueDialog(queue, { id: 'b' });
    expect(currentDialog(queue)?.id).toBe('a');
  });

  test('répondre au dialogue courant affiche le suivant', () => {
    let queue: Item[] = [{ id: 'a' }, { id: 'b' }];
    queue = dismissDialog(queue, 'a');
    expect(currentDialog(queue)?.id).toBe('b');
  });

  test('une réponse pour un dialogue déjà fermé ne retire rien', () => {
    const queue: Item[] = [{ id: 'a' }, { id: 'b' }];
    expect(dismissDialog(queue, 'a')).toEqual([{ id: 'b' }]);
    expect(dismissDialog([{ id: 'b' }], 'a')).toEqual([{ id: 'b' }]);
  });

  test('une file vide n\'a pas de dialogue courant', () => {
    expect(currentDialog([])).toBeNull();
    expect(dismissDialog([{ id: 'a' }], 'a')).toEqual([]);
  });

  test('les fonctions ne mutent pas la file d\'origine', () => {
    const queue: Item[] = [{ id: 'a' }];
    enqueueDialog(queue, { id: 'b' });
    dismissDialog(queue, 'a');
    expect(queue).toEqual([{ id: 'a' }]);
  });
});
