// Renders media/overview/index.html to an mp4, frame by frame (Playwright -> ffmpeg).
// Assets live next to index.html: studio_ratings.png (studio after "What if 1"), Jack and crew PNGs, hills.png. Usage: node render.js <workdir> <out.mp4>
const {chromium}=require('playwright');const {spawn}=require('child_process');
const dir=process.argv[2]||'/tmp/mv', out=process.argv[3]||dir+'/video_silent.mp4';
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+dir+'/index.html');await p.waitForTimeout(800);
const total=await p.evaluate(()=>TOTAL);const fps=30;const n=Math.round(total*fps);
const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',out]);
for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/fps);const buf=await p.screenshot({type:'jpeg',quality:92});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%300===0)console.log('frame',i,'/',n);}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done',out);})();
