// +page.server.ts
// Lädt die Übersicht auf dem Server; der Browser bekommt nur die fertigen Daten, nie den Token.
import { error } from '@sveltejs/kit';
import { loadOverview } from '$lib/server/overview';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => {
  try {
    return await loadOverview();
  } catch (e) {
    error(500, e instanceof Error ? e.message : String(e));
  }
};
