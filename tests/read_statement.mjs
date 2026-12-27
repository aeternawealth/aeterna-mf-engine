/* Reads a statement the way /portfolio-tracker/ does, in node: node read_statement.mjs <file> [password] -> JSON */
import {readFileSync} from 'node:fs';import {createRequire} from 'node:module';import {inflateRawSync} from 'node:zlib';
const require=createRequire(import.meta.url),at=new URL('../site/sections/',import.meta.url);
const R=require(new URL('tracker_files.js',at).pathname),[,,file,password]=process.argv,buf=readFileSync(file);let r;
if(/\.pdf$/i.test(file)){const P=await import(new URL('pdfjs/pdf.min.js',at));P.GlobalWorkerOptions.workerSrc=new URL('pdfjs/pdf.worker.min.js',at).href;
 const d=await P.getDocument({data:new Uint8Array(buf),password,verbosity:0,isEvalSupported:false,useSystemFonts:false}).promise;let L=[];
 for(let i=1;i<=d.numPages;i++){const c=await(await d.getPage(i)).getTextContent();L=L.concat(R.lines(c.items.map(o=>({s:o.str||'',x:o.transform[4],y:o.transform[5],w:o.width})),i))}r=R.pdf(L);await d.destroy()}
else if(/\.xlsx$/i.test(file))r=R.table(await R.xlsx(buf,async b=>inflateRawSync(b)));
else r=R.table([R.csv(buf.toString('utf8'))]);
process.stdout.write('\n'+JSON.stringify({read:r,facts:R.facts(r).map(g=>({who:g.who,list:g.list.map(o=>({...o,now:R.settle(o)}))}))}));
