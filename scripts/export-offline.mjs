import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const folder=path.dirname(fileURLToPath(import.meta.url));
const source=path.resolve(folder,'../dist');
const output=path.resolve(folder,'../.cache/' + (process.argv.includes('--languages') ? 'languages' : 'offline'));
if(fs.existsSync(output))throw Error('Output already exists. Preserve your previous export by moving .cache/offline first.');
if(!fs.readFileSync(path.join(source,'index.html'),'utf8').includes('noindex, nofollow'))throw Error('Preview required');
const approved=['.webp','.svg','.png','.css','.js','.woff2','.ico','.txt','.html','.mp4','.webm','.xml','.wasm','.pdf'];
const pages=[];
const uri=code=>'data:text/javascript;base64,'+Buffer.from(code).toString('base64');
const js=key=>fs.readFileSync(path.resolve(source,'_astro',key),'utf8');
const inlineShared = code => code.replace(/from"(\.\/(?:scroll|messages)\.[^"]+\.js)"/g, (_, key) => 'from"' + uri(js(key)) + '"');
function bundle(name){
  let entry=fs.readFileSync(path.join(source,name),'utf8');
  entry=inlineShared(entry);
  if(name.includes('FileField')){
    // Offline file URLs cannot use module fetch. Keep the same DXF reader with its helpers
    // in a data URL and instantiate its worker from the packaged worker code.
    const api=entry.replace(/document\.querySelectorAll\(\x60\[data-upload\]\x60\)\.forEach\(\w+\);/,'');
    if(api===entry)throw Error('File field init changed');
    entry=entry.replace(/import\(\x60(\.\/dxf\.[^\x60]+\.js)\x60\)/g,(_,key)=>{
      let dxf=inlineShared(js(key)).replace(/from"\.\/FileField[^"]+\.js"/g,'from"'+uri(api)+'"');
      dxf=dxf.replace(/new Worker\(new URL\(\x60\/(_astro\/workers\/[^\x60]+)\x60[^)]*\),/g,(_,file)=>'new Worker("'+uri(fs.readFileSync(path.join(source,file),'utf8'))+'",');
      if(dxf.includes('import.meta.url'))throw Error('Worker path missed');
      return 'import("'+uri(dxf)+'")';
    });
  }
  return entry.replaceAll('</script>', '<\\/script>');
}
for(const file of fs.readdirSync(source,{recursive:true})){
  const src=path.join(source,file),dest=path.join(output,file);
  if(!fs.statSync(src).isFile()||!approved.includes(path.extname(file)))continue;
  if(/(^|[\\/])column[\\/]cage\.(webm|webp|mp4)$/.test(file)||file.endsWith('stack.webp'))continue;
  if(file.endsWith('.js')||file.endsWith('.woff2'))continue;
  const depth=file.split(path.sep).length-1;
  const base='../'.repeat(depth)||'./';
  fs.mkdirSync(path.dirname(dest),{recursive:true});
  if(file.endsWith('.html')){
    let code=fs.readFileSync(src,'utf8').replace(/<link rel="preload" [^>]*as="font"[^>]*>/g,'');
    code=code.replace(/<script type="module" src="\/(\_astro\/[^"]+.js)"><\/script>/g,(_,name)=>'<script type="module">'+bundle(name)+'</script>');
    code=code.replace(/(src|href|poster)="\/([^"]*)"/g,(_,attr,val)=>{
      const [,route,tail]=/^([^?#]*)(.*)$/.exec(val);
      return attr+'="'+base+route+((!route||route.endsWith('/'))?'index.html':'')+tail+'"';
    });
    code=code.replace(/srcset="([^"]+)"/g,(_,v)=>'srcset="'+v.replace(/(^|,\s*)\//g,(_,sep)=>sep+base)+'"');
    code=code.replace(/content="0;url=\/([^"]+)"/g,(_,key)=>'content="0;url='+base+key+'index.html"');
    code=code.replace(/url\(\/(fonts|images)\//g,'url('+base+'$1/');
    // The local review build must remain non-submitting, including on file://.
    code=code.replace('<head>','<head><meta http-equiv="Content-Security-Policy" content="form-action \'none\';connect-src \'none\';object-src \'none\';base-uri \'none\'">');
    fs.writeFileSync(dest,code);
    pages.push(file);
  } else if(file.endsWith('.css')){
    let css=fs.readFileSync(src,'utf8').replace(/url\(\/(fonts|images)\//g,'url('+base+'$1/');
    // Browsers disagree about local font URLs, so make the portable CSS self-contained.
    css=css.replace(/url\(\.\.\/(fonts\/[^)]+\.woff2)\)/g,(_,key)=>'url(data:font/woff2;base64,'+fs.readFileSync(path.join(source,key)).toString('base64')+')');
    fs.writeFileSync(dest,css);
  } else fs.copyFileSync(src,dest);
}
console.log('Ready',pages.length,'static HTML files',output);
