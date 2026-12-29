import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';
const license = await readFile('node_modules/three/LICENSE', 'utf8');
const out = '../../docs/explore/';
await build({
  stdin: {
    contents: `export * as THREE from 'three';
      export { OrbitControls } from 'three/addons/controls/OrbitControls.js';
      export { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';`,
    resolveDir: process.cwd()
  },
  bundle:true, minify:true, target:'es2020', format:'iife',
  globalName:'Gujian3D', outfile:out+'three.min.js', legalComments:'none',
  banner:{js:'/*! Three.js r180\n' + license + '*/'}
});
await writeFile(out+'THREE.txt',license);
