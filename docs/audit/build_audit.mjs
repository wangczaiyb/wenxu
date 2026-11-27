import {build} from '../../frontend/node_modules/vite/dist/node/index.js';
import vue from '../../frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
await build({configFile:false,root:path.join(root,'frontend'),plugins:[vue()],
 resolve:{alias:{'@':path.join(root,'frontend/src')}},
 cacheDir:path.join(root,'docs/audit/runtime/vite-cache-build'),
 build:{outDir:path.join(root,'docs/audit/runtime/build'),emptyOutDir:false,chunkSizeWarningLimit:1600}});
