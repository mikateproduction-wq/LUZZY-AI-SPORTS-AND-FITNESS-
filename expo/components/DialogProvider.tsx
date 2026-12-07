import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';

import { ConfirmDialog } from '@/components/ConfirmDialog';
import { currentDialog, dismissDialog, enqueueDialog } from '@/components/dialogQueue';
import { useLanguage } from '@/contexts/LanguageContext';

export interface ConfirmOptions {
  title: string;
  message?: string;
  /** Libellé du bouton de confirmation, déjà traduit. */
  confirmLabel: string;
  /** Libellé d'annulation, déjà traduit. Par défaut : « Annuler ». */
  cancelLabel?: string;
  destructive?: boolean;
}

export interface DialogApi {
  /** Affiche une confirmation et attend la réponse. Résout true uniquement sur confirmation. */
  showConfirm: (options: ConfirmOptions) => Promise<boolean>;
  /** Affiche un message d'erreur ou une information simple. Résout quand il est fermé. */
  showError: (message: string, title?: string) => Promise<void>;
}

interface DialogRequest {
  id: string;
  title: string;
  message?: string;
  confirmLabel: string;
  cancelLabel?: string;
  destructive: boolean;
  resolve: (confirmed: boolean) => void;
}

const DialogContext = createContext<DialogApi | null>(null);

export function DialogProvider({ children }: { children: React.ReactNode }) {
  const { t } = useLanguage();
  const [queue, setQueue] = useState<DialogRequest[]>([]);
  const counterRef = useRef<number>(0);
  const translateRef = useRef(t);
  useEffect(() => {
    translateRef.current = t;
  }, [t]);

  const enqueue = useCallback((request: Omit<DialogRequest, 'id'>) => {
    counterRef.current += 1;
    const id = `dialog-${counterRef.current}`;
    setQueue((prev) => enqueueDialog(prev, { ...request, id }));
  }, []);

  const showConfirm = useCallback(
    (options: ConfirmOptions) =>
      new Promise<boolean>((resolve) => {
        enqueue({
          title: options.title,
          message: options.message,
          confirmLabel: options.confirmLabel,
          cancelLabel: options.cancelLabel ?? translateRef.current('common.cancel'),
          destructive: options.destructive ?? false,
          resolve,
        });
      }),
    [enqueue]
  );

  const showError = useCallback(
    (message: string, title?: string) =>
      new Promise<void>((resolve) => {
        enqueue({
          title: title ?? translateRef.current('common.error'),
          message,
          confirmLabel: translateRef.current('common.ok'),
          destructive: false,
          resolve: () => resolve(),
        });
      }),
    [enqueue]
  );

  const current = currentDialog(queue);

  const answer = useCallback(
    (confirmed: boolean) => {
      if (!current) return;
      const { id, resolve } = current;
      setQueue((prev) => dismissDialog(prev, id));
      resolve(confirmed);
    },
    [current]
  );

  const api = useMemo<DialogApi>(() => ({ showConfirm, showError }), [showConfirm, showError]);

  return (
    <DialogContext.Provider value={api}>
      {children}
      <ConfirmDialog
        visible={current !== null}
        title={current?.title ?? ''}
        message={current?.message}
        confirmLabel={current?.confirmLabel ?? ''}
        cancelLabel={current?.cancelLabel}
        destructive={current?.destructive ?? false}
        onConfirm={() => answer(true)}
        onCancel={() => answer(false)}
      />
    </DialogContext.Provider>
  );
}

export function useDialog(): DialogApi {
  const context = useContext(DialogContext);
  if (!context) {
    throw new Error('useDialog must be used within a DialogProvider');
  }
  return context;
}
