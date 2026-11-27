import {createServer} from '../../frontend/node_modules/vite/dist/node/index.js';
import vue from '../../frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs';
import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
for(const [port,mode] of [[5192,'development'],[5193,'browser']]){
 const server=await createServer({configFile:false,mode,root:path.join(root,'frontend'),plugins:[vue()],resolve:{alias:{'@':path.join(root,'frontend/src')}},cacheDir:path.join(root,`docs/publication/runtime/vite-${mode}`),server:{host:'127.0.0.1',port,strictPort:true,proxy:mode==='development'?{'/api':{target:'http://127.0.0.1:8025',changeOrigin:true},'/health':{target:'http://127.0.0.1:8025',changeOrigin:true}}:undefined}});
 await server.listen();server.printUrls();
}
