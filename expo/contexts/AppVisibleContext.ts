import { createContext, useContext } from 'react';

/**
 * Vrai une fois l'application affichée. Elle est montée derrière la fin de la vidéo d'introduction :
 * ce qui ouvre une fenêtre système (autorisation de localisation) attend qu'elle soit visible.
 */
const AppVisibleContext = createContext<boolean>(true);

export const AppVisibleProvider = AppVisibleContext.Provider;

export function useAppVisible(): boolean {
  return useContext(AppVisibleContext);
}
