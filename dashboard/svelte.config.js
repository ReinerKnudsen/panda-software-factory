// svelte.config.js
// adapter-node, damit das Dashboard nach `npm run build` mit `npm start` als
// kleiner lokaler Node-Server laufen kann (kein Hosting nötig).
import adapter from '@sveltejs/adapter-node';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
  preprocess: vitePreprocess(),
  kit: { adapter: adapter() }
};

export default config;
