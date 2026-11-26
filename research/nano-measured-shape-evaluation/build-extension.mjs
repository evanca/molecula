import {build} from 'vite';
import {copyFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=dirname(fileURLToPath(import.meta.url));
await build({configFile:false,root:join(root,'browser'),build:{outDir:join(root,'extension'),emptyOutDir:false,minify:false,sourcemap:false},logLevel:'warn'});
await copyFile(join(root,'browser/manifest.json'),join(root,'extension/manifest.json'));
console.log('Built Firebase SDK extension; no configuration or credentials embedded.');
