/* Reads a statement the way /portfolio-tracker/ does, in node: node read_statement.mjs <file> [password] -> JSON: what was read, the files as they are kept, and the list they make */
import {readFileSync} from 'node:fs';import {createRequire} from 'node:module';import {inflateRawSync} from 'node:zlib';
const require=createRequire(import.meta.url),at=new URL('../site/sections/',import.meta.url);
const R=require(new URL('tracker_files.js',at).pathname),[,,file,password]=process.argv,buf=readFileSync(file);let r;
if(/\.pdf$/i.test(file)){const P=await import(new URL('pdfjs/pdf.min.js',at));P.GlobalWorkerOptions.workerSrc=new URL('pdfjs/pdf.worker.min.js',at).href;
 const d=await P.getDocument({data:new Uint8Array(buf),password,verbosity:0,isEvalSupported:false,useSystemFonts:false}).promise;let L=[];
 for(let i=1;i<=d.numPages;i++){const c=await(await d.getPage(i)).getTextContent();L=L.concat(R.lines(R.items(c.items),i))}r=R.pdf(L);await d.destroy()}
else if(/\.xlsx$/i.test(file))r=R.table(await R.xlsx(buf,async b=>inflateRawSync(b)));
else r=R.table([R.csv(buf.toString('utf8'))]);
const D=require(new URL('tracker_join.js',at).pathname),F=(r.kind==='none'?[]:D.files(r,'2026-12-28')).map((f,i)=>({...f,id:'f'+i,p:'a'}));
process.stdout.write('\n'+JSON.stringify({read:r,files:F,list:D.all(F,[{id:'a'}],null).items.map(x=>({isin:x.isin,name:x.rows[0].name,now:x.s}))}));
