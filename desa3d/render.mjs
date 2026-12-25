// Render satu episode template 3D desa: three.js headless frame-by-frame + mux VO/musik.
// Pakai: node render.mjs <folder-episode> <keluaran.mp4> [musik.mp3]
// Folder episode: lines.txt, episode.json, vo/vo0.wav..voN.wav
// Env: CHROME_PATH (jalur chrome-headless-shell), FRAMES_LIMIT (uji singkat)
import puppeteer from 'puppeteer-core';
import {spawn, execSync} from 'child_process';
import fs from 'fs'; import path from 'path'; import http from 'http';
import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const EP_DIR=path.resolve(process.argv[2]), OUT=path.resolve(process.argv[3]);
let MUSIC=process.argv[4]?path.resolve(process.argv[4]):null; // musik per episode: episode.json 'musik' -> ../../assets/
const lines=fs.readFileSync(path.join(EP_DIR,'lines.txt'),'utf8').trim().split('\n').map(s=>s.trim());
const episode=JSON.parse(fs.readFileSync(path.join(EP_DIR,'episode.json'),'utf8'));
if(!MUSIC&&episode.musik){const cand=path.resolve(EP_DIR,'..','..','assets',episode.musik);if(fs.existsSync(cand))MUSIC=cand;else console.log('musik episode tidak ditemukan:',cand);}
console.log('musik',MUSIC);
const voFile=i=>{const w=path.join(EP_DIR,'vo','vo'+i+'.wav');return fs.existsSync(w)?w:path.join(EP_DIR,'vo','vo'+i+'.mp3');};
const durs=lines.map((_,i)=>parseFloat(execSync(
 `ffprobe -v error -show_entries format=duration -of csv=p=0 "${voFile(i)}"`).toString()));
const starts=[];let t=0.3;for(const d of durs){starts.push(t);t+=d+0.45;}
const TOTAL=t+0.8;episode._total=TOTAL;const FPS=24,FRAMES=Math.round(TOTAL*FPS);
console.log('episode',episode.judul||EP_DIR,'total',TOTAL.toFixed(2),'frames',FRAMES);
const chrome=process.env.CHROME_PATH||execSync(
 `find "${HERE}" -name chrome-headless-shell -type f 2>/dev/null | head -1`).toString().trim()
 || execSync('which chromium chromium-browser google-chrome 2>/dev/null | head -1').toString().trim();
if(!chrome)throw new Error('chrome-headless-shell tidak ditemukan; set CHROME_PATH');
const browser=await puppeteer.launch({executablePath:chrome,headless:'new',
 args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader',
 '--enable-unsafe-swiftshader','--hide-scrollbars']});
const page=await browser.newPage();
await page.setViewport({width:810,height:1440,deviceScaleFactor:1});
await page.evaluateOnNewDocument((L,S,D,E)=>{window.__LINES__=L;window.__STARTS__=S;
 window.__DURS__=D;window.__EPISODE__=E;},lines,starts,durs,episode);
page.on('pageerror',e=>console.error('PAGEERROR',e.message));
const MIME={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json'};
const srv=http.createServer((req,res)=>{
 const p=path.join(HERE,decodeURIComponent(req.url.split('?')[0]));
 fs.readFile(p,(e,d)=>{if(e){res.writeHead(404);res.end();return;}
  res.writeHead(200,{'Content-Type':MIME[path.extname(p)]||'application/octet-stream'});res.end(d);});});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));
await page.goto(`http://127.0.0.1:${srv.address().port}/scene.html`,{waitUntil:'load'});
await page.waitForFunction('window.__ready===true',{timeout:60000});
const silent=OUT.replace(/\.mp4$/,'-silent.mp4');
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(FPS),'-i','-',
 '-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-profile:v','high',
 '-crf','21','-preset','medium','-movflags','+faststart',silent],
 {stdio:['pipe','inherit','inherit']});
const t0=Date.now();
const LIMIT=process.env.FRAMES_LIMIT?parseInt(process.env.FRAMES_LIMIT):FRAMES;
for(let f=0;f<LIMIT;f++){
 await page.evaluate(tt=>window.renderFrame(tt),f/FPS);
 const buf=await page.screenshot({type:'jpeg',quality:92});
 if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));
 if(f%240===0)console.log(f,'/',FRAMES,((Date.now()-t0)/1000).toFixed(0)+'s');
}
ff.stdin.end();await new Promise(r=>ff.on('close',r));
await browser.close();srv.close();
console.log('render seconds',((Date.now()-t0)/1000).toFixed(1));
// mux VO (adelay per baris) + musik rendah
const inputs=['-i',silent];
lines.forEach((_,i)=>inputs.push('-i',voFile(i)));
if(MUSIC)inputs.push('-stream_loop','-1','-i',MUSIC);
let fc='';lines.forEach((_,i)=>{fc+=`[${i+1}:a]adelay=${Math.round(starts[i]*1000)}|${Math.round(starts[i]*1000)}[a${i}];`;});
let mixIn=lines.map((_,i)=>`[a${i}]`).join('');
if(MUSIC){fc+=`[${lines.length+1}:a]volume=0.12,atrim=0:${TOTAL.toFixed(2)}[mus];`;mixIn+='[mus]';}
fc+=`${mixIn}amix=inputs=${lines.length+(MUSIC?1:0)}:duration=longest:normalize=0[aout]`;
execSync(['ffmpeg','-v','error','-y',...inputs,'-filter_complex',fc,'-map','0:v','-map','[aout]',
 '-c:v','copy','-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-t',TOTAL.toFixed(2),
 '-movflags','+faststart',OUT].map(a=>`"${a}"`).join(' '),{stdio:'inherit'});
fs.unlinkSync(silent);
console.log('selesai',OUT);
