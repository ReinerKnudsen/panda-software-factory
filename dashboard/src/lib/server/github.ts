// github.ts
// Kleiner Lese-Client für die GitHub-REST-API. Läuft nur auf dem Server
// (Ordner `server/`), damit der Token nie im Browser landet.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { env } from '$env/dynamic/private';

/** Basis-URL der GitHub-REST-API. */
const API_BASE = 'https://api.github.com';

/** Obergrenze für Seiten pro Abfrage, damit ein Fehler nie endlos blättert. */
const MAX_PAGES = 10;

let cachedToken: string | undefined;

/**
 * Der Token kommt aus `GITHUB_TOKEN` (z. B. in `.env`), sonst vom angemeldeten
 * GitHub-CLI (`gh auth token`). So braucht man lokal meist gar nichts einzurichten.
 */
async function getToken(): Promise<string> {
  if (env.GITHUB_TOKEN) return env.GITHUB_TOKEN;
  if (cachedToken) return cachedToken;
  try {
    const { stdout } = await promisify(execFile)('gh', ['auth', 'token']);
    cachedToken = stdout.trim();
    return cachedToken;
  } catch {
    throw new Error('Kein GitHub-Token: GITHUB_TOKEN in .env setzen oder `gh auth login` ausführen.');
  }
}

/** Nächste Seite aus dem `Link`-Header, z. B. `<...&page=2>; rel="next"`. */
function nextPageUrl(link: string | null): string | undefined {
  return link?.match(/<([^>]+)>;\s*rel="next"/)?.[1];
}

async function request(url: string): Promise<Response> {
  const response = await fetch(url, {
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: `Bearer ${await getToken()}`,
      'X-GitHub-Api-Version': '2022-11-28'
    }
  });
  if (!response.ok) {
    throw new Error(`GitHub ${response.status} für ${new URL(url).pathname}`);
  }
  return response;
}

/** Holt eine Liste und blättert über alle Seiten. */
export async function getList<T>(path: string): Promise<T[]> {
  const items: T[] = [];
  let url: string | undefined = `${API_BASE}${path}`;
  for (let page = 0; url && page < MAX_PAGES; page++) {
    const response = await request(url);
    items.push(...((await response.json()) as T[]));
    url = nextPageUrl(response.headers.get('link'));
  }
  return items;
}

/** Holt ein einzelnes Objekt, z. B. die Antwort von `/actions/runs`. */
export async function getObject<T>(path: string): Promise<T> {
  return (await (await request(`${API_BASE}${path}`)).json()) as T;
}
