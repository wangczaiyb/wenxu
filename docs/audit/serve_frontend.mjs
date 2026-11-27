import { createServer } from '../../frontend/node_modules/vite/dist/node/index.js';
import vue from '../../frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const server = await createServer({
  root: path.join(root, 'frontend'),
  configFile: false,
  plugins: [vue()],
  resolve: {alias: {'@': path.join(root, 'frontend/src')}},
  cacheDir: path.join(root, 'docs/audit/runtime/vite-cache'),
  server: {host:'127.0.0.1', port:5179, strictPort:true,
    proxy: {'/api': {target:'http://127.0.0.1:8011',changeOrigin:true},
            '/health': {target:'http://127.0.0.1:8011',changeOrigin:true}}}
});
await server.listen();
server.printUrls();
