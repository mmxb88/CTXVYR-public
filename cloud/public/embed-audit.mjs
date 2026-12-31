import {readFileSync,writeFileSync} from 'node:fs';
const path=new URL('public.mjs',import.meta.url);let source=readFileSync(path,'utf8');
for(const [route,file,type] of [['/audit','audit.html','text/html'],['/audit.js','audit.js','application/javascript']]){
 const line=`  if(p===${JSON.stringify(route)})return reply(${JSON.stringify(readFileSync(new URL(file,import.meta.url),'utf8'))},200,${JSON.stringify(type)});`;
 const marker=`  if(p===${JSON.stringify(route)})`;
 if(source.includes(marker))source=source.split('\n').map(x=>x.startsWith(marker)?line:x).join('\n');
 else source=source.replace("  if(p==='/review')",line+"\n  if(p==='/review')");
}
if(process.argv.includes('--check')){if(source!==readFileSync(path,'utf8'))throw Error('Audit embedding stale');}else writeFileSync(path,source);
