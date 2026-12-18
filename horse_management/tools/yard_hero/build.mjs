// Build the 3D racing yard of the home page hero into one file:
// static/marketing/yard/yard.js. Commit the result.
//
// Run (from horse_management/tools/yard_hero/):
//   npm ci
//   npm run build
//
// three.js is bundled in, so the page loads one file and no CDN.
import { build } from 'esbuild';

await build({
    entryPoints: [new URL('./src/yard.js', import.meta.url).pathname],
    outfile: new URL('../../static/marketing/yard/yard.js', import.meta.url).pathname,
    bundle: true,
    format: 'iife',
    minify: true,
    logLevel: 'warning',
    banner: {
        js: '/* EquiTab home hero: the racing yard in 3D (source: tools/yard_hero). '
            + 'Includes three.js (MIT License, Copyright 2010-2024 three.js authors, threejs.org). */',
    },
});
console.log('static/marketing/yard/yard.js: built');
