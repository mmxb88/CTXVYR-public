// Rebuild embedded assets without modifying the Worker routing or headers.
import {readFileSync, writeFileSync} from 'node:fs';
const target=new URL('worker.mjs',import.meta.url);
const source=readFileSync(target,'utf8');
const end=source.indexOf(';\nexport default');
if(!source.startsWith('const pages=')||end<0)throw Error('Unknown Worker format');
const pages=JSON.parse(source.slice('const pages='.length,end));
for(const [route,value] of Object.entries(pages)){
 const file=route==='/'?'index.html':route==='/en/'?'en/index.html':route.slice(1);
 value[0]=readFileSync(new URL(file,import.meta.url),'utf8');
}
const output='const pages='+JSON.stringify(pages)+source.slice(end);
if(process.argv.includes('--check')){
 if(source!==output)throw Error('Embedded site is stale: run node site/embed-site.mjs');
 console.log('Embedded site matches all source assets');
}else writeFileSync(target,output);
