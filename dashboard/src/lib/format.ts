// format.ts
// Zeitangaben für Menschen: „vor 3 Min.“ liest sich am Board schneller als ein Zeitstempel.

/** Relative Zeit auf Deutsch, z. B. „gerade eben“, „vor 5 Min.“, „vor 2 Std.“, „vor 3 Tagen“. */
export function formatRelative(iso: string, now: Date = new Date()): string {
  const minutes = Math.floor((now.getTime() - new Date(iso).getTime()) / 60_000);
  if (minutes < 1) return 'gerade eben';
  if (minutes < 60) return `vor ${minutes} Min.`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `vor ${hours} Std.`;
  const days = Math.floor(hours / 24);
  return days === 1 ? 'vor 1 Tag' : `vor ${days} Tagen`;
}

/** Uhrzeit in lokaler Zeit, z. B. „20:15“. */
export function formatClock(iso: string): string {
  return new Date(iso).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' });
}
