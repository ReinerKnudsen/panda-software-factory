// repos.ts
// Liest die Liste der angebundenen Repos aus `repos.yml` im Factory-Repo.
// `panda onboard` pflegt diese Datei; das Dashboard nutzt sie nur lesend.
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { parse } from 'yaml';
import { env } from '$env/dynamic/private';

/** Standardpfad: das Dashboard liegt in `dashboard/`, die Liste eine Ebene höher. */
const DEFAULT_REPOS_FILE = '../repos.yml';

export async function loadRepos(): Promise<string[]> {
  const file = resolve(env.PANDA_REPOS_FILE || DEFAULT_REPOS_FILE);
  const data = parse(await readFile(file, 'utf8')) as { repos?: unknown };
  if (!Array.isArray(data?.repos)) {
    throw new Error(`${file} enthält keine Liste \`repos:\`.`);
  }
  return data.repos.filter((r): r is string => typeof r === 'string' && r.includes('/'));
}
