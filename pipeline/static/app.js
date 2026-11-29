'use strict';
const $ = id => document.getElementById(id);
const names = ['Original Image','Object Removal','Room Restyling','Virtual Staging','ImageFinisher'];
let state = {original:null,steps:[null,null,null,null],busy:null,error:null,latest:0};
let selected=0, connected=false, pending=false, socket, brushMode='paint', drawing=false, previousPoint=null, maskKey='', controlsKey='';

const imgurl = name => '/images/'+encodeURIComponent(name);
const record = n => state.steps[n-1];
const input = n => { for(let i=n-1;i>0;i--) if(record(i)?.output) return record(i).output; return state.original; };
const output = n => n===0?state.original:record(n)?.status==='skipped'?input(n):record(n)?.output;
const status = n => n===0?(state.original?'Uploaded · Locked':'Upload required'):state.busy===n?'Running':state.error?.stage===n?'Failed':record(n)?.status==='completed'?'Completed':record(n)?.status==='skipped'?'Skipped':n<=state.latest?'Ready':'Waiting';
function select(n){const target=Math.min(Math.max(0,n),state.latest);if(target!==selected){selected=target;controlsKey='';maskKey='';drawing=false;}render();}
function setState(s){
 const old=state;
 if((s.revision??0)<(old.revision??0))return;
 state=s;
 if(old.original!==s.original){selected=s.original?1:0;controlsKey='';maskKey='';}
 else {
  const prior=old.steps[selected-1],current=s.steps[selected-1];
  if(JSON.stringify(prior)!==JSON.stringify(current)){controlsKey='';maskKey='';}
  const target=Math.min(selected,state.latest);if(target!==selected){selected=target;controlsKey='';maskKey='';}
 }
 render();
}
function connect(){
 socket=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');
 socket.onopen=()=>{connected=true;render();};
 let initial=true;socket.onmessage=e=>{const msg=JSON.parse(e.data);if(msg.event==='state'){if(initial){initial=false;state={...state,revision:-1};}setState(msg.state);}};
 socket.onclose=()=>{connected=false;render();setTimeout(connect,1000);};
 socket.onerror=()=>socket.close();
}
async function api(url,body){
 pending=true;render();
 try{const r=await fetch(url,{method:'POST',body,headers:body instanceof FormData?{}:{'Content-Type':'application/json'}});const s=await r.json();if(!r.ok)throw Error(s.error||'Request failed');setState(s);return true;}
 catch(e){$('notice').textContent=e.message;$('notice').className='error';return false;}
 finally{pending=false;updateButtons();}
}
function readOptions(){const data={};$('settings').querySelectorAll('[data-opt]').forEach(e=>{data[e.dataset.opt]=e.type==='number'||e.type==='range'?(e.value===''?(e.dataset.opt==='seed'?42:null):Number(e.value)):e.value;});return data;}
function field(key,label,html){return `<label for="opt-${key}">${label}</label>${html}`;}
function dropdown(key,label,values){return field(key,label,`<select id="opt-${key}" data-opt="${key}">${values.map(v=>{const [value,caption]=Array.isArray(v)?v:[v,v.replaceAll('_',' ')];return `<option value="${value}">${caption}</option>`;}).join('')}</select>`);}
function number(key,label,value,step='1'){return field(key,label,`<input id="opt-${key}" data-opt="${key}" type="number" value="${value}" step="${step}">`);}
function text(key,label){return field(key,label,`<textarea id="opt-${key}" data-opt="${key}"></textarea>`);}
function settings(){
 const key=state.original+'|'+selected;
 if(controlsKey===key)return;controlsKey=key;
 let html=`<h2>${names[selected]}</h2>`;
 if(selected===0)html+=`<p>${state.original?'The original photograph is locked for this editing session.':'Upload a photograph to get started.'}</p>`;
 if(selected===1)html+=`<p>Paint over unwanted furniture or objects on the left image.</p><label for="brushSize">Brush size <span id="brushLabel">40</span> px</label><input id="brushSize" type="range" min="5" max="150" value="40"><div class="brushes"><button id="paint" class="active">Paint</button><button id="erase">Erase</button><button id="clear">Clear</button></div>`;
 if(selected===2)html+=`<p>Change the room's appearance before furnishing it.</p>${dropdown('style','Design style',[['scandinavian','Scandinavian'],['midcentury','Mid-century Modern'],['farmhouse','Modern Farmhouse']])}${field('strength','Strength <span id="strengthValue">0.50</span>',`<input id="opt-strength" data-opt="strength" type="range" min="0" max="1" step="0.05" value="0.5">`)}<details><summary>Advanced</summary>${text('prompt','Custom prompt override')}${number('guidance','Guidance',1,'0.1')}${number('seed','Seed',42)}${text('negative_prompt','Negative prompt')}${dropdown('resolution','Resolution',['1024','768','512'])}</details>`;
 if(selected===3)html+=`<p>Furnish the room with a consistent design.</p>${dropdown('room_type','Room type',[['living_room','Living room'],['bedroom','Bedroom'],['dining_room','Dining room'],['home_office','Home office']])}${dropdown('style','Design style',[['scandinavian','Scandinavian'],['modern','Modern'],['farmhouse','Farmhouse'],['minimalist','Minimalist'],['coastal','Coastal']])}${dropdown('furnishing','Furnishing level',[['balanced','Balanced'],['minimal','Minimal'],['full','Fully furnished']])}<details><summary>Advanced</summary>${text('custom_notes','Custom notes')}${number('seed','Seed',42)}</details>`;
 if(selected===4)html+=`<p>Automatically correct color balance, exposure, and contrast using the original photograph as reference.</p><p>Switch the left viewer to <strong>Original reference</strong> to compare the lighting.</p>`;
 if(selected>=2)html+='<div id="diagnostics"></div>';
 $('settings').innerHTML=html;
 const opts=record(selected)?.options||{};
 for(const [k,v] of Object.entries(opts)){const el=$('opt-'+k);if(el)el.value=v??'';}
 if(selected===2){$('opt-prompt').placeholder='Leave blank to use the selected style preset.';const show=()=>$('strengthValue').textContent=Number($('opt-strength').value).toFixed(2);$('opt-strength').oninput=show;show();}
 const diag=$('diagnostics'), meta=record(selected)?.metadata;
 if(diag&&meta){
  if(meta.prompt){const d=document.createElement('details'),summary=document.createElement('summary'),p=document.createElement('p');summary.textContent=meta.stub?'Prepared prompt (stub)':'Generated prompt';p.textContent=meta.prompt;d.append(summary,p);diag.append(d);}
  if(selected===4){const p=document.createElement('p');p.className='diagnostic';p.textContent=meta.stub?'Stub: image copied. No color correction measured.':meta.reference_coverage_pct==null?'No correction report returned.':`Reference matching: ${meta.reference_coverage_pct}% · ${meta.reference_match?'matched':'not matched'}\nLAB a/b shift: ${meta.lab_a_shift}, ${meta.lab_b_shift}\nLuminance shift: ${meta.luminance_shift} · Contrast gain: ${meta.contrast_gain}`;diag.append(p);}
 }
 if(selected===1){brushMode='paint';$('brushSize').oninput=()=>{$('brushLabel').textContent=$('brushSize').value;};$('paint').onclick=()=>mode('paint');$('erase').onclick=()=>mode('erase');$('clear').onclick=()=>ctx.clearRect(0,0,canvas.width,canvas.height);}
}
function mode(m){brushMode=m;$('paint').classList.toggle('active',m==='paint');$('erase').classList.toggle('active',m==='erase');}
function image(el,name){if(!name){el.hidden=true;el.removeAttribute('src');return;}el.hidden=false;const url=imgurl(name);if(el.getAttribute('src')!==url)el.src=url;}
function render(){
 $('connection').classList.toggle('connected',connected);$('connection').lastElementChild.textContent=connected?'Connected':'Disconnected';
 $('steps').replaceChildren(...names.map((name,n)=>{const b=document.createElement('button');const st=status(n);b.className='step '+(selected===n?'selected ':'')+st.toLowerCase().split(' ')[0];b.innerHTML=`<span class="number">${st==='Completed'||n===0&&state.original?'✓':st==='Skipped'?'–':n}</span><span><strong>${name}</strong><small>${st}</small></span>`;b.onclick=()=>select(n);return b;}));
 $('stageTitle').textContent=names[selected];$('notice').textContent=state.error?`${names[state.error.stage]}: ${state.error.message}`:state.busy?`${names[state.busy]} is running…`:'';$('notice').className=state.error?'error':'';
 $('uploadPanel').hidden=!!state.original;$('viewer').hidden=!state.original;
 settings();
 const ref=$('reference');ref.hidden=selected!==4;
 const left=selected===0||selected===4&&ref.value==='original'?state.original:input(selected);
 const right=output(selected);
 $('beforeLabel').textContent=selected===0?'ORIGINAL':selected===4&&ref.value==='original'?'ORIGINAL REFERENCE':'BEFORE';
 image($('before'),left);image($('after'),right);
 $('emptyAfter').hidden=!!right;$('emptyAfter').textContent=state.busy===selected?'Processing…':'Run this stage to see the result';
 $('beforeCaption').textContent=selected===0?'Untouched photograph':selected===4&&ref.value==='original'?'Locked original reference':'Stage input';
 $('afterCaption').textContent=right?(selected===0?'Original photograph':record(selected)?.status==='skipped'?'Skipped · unchanged':'Stage result'):'';
 canvas.hidden=selected!==1||!left;
 if(selected===1&&left){const key=left+'|'+(record(1)?.mask||'');if(maskKey!==key){maskKey=key;prepareMask();}else fitMask();}
 $('history').replaceChildren(...names.flatMap((name,n)=>{const src=n===0?state.original:record(n)?.output;if(!src)return [];const b=document.createElement('button');b.className='thumb'+(selected===n?' selected':'');const im=document.createElement('img');im.src=imgurl(src);im.alt=name;const caption=document.createElement('span');caption.textContent=name;b.append(im,caption);b.onclick=()=>select(n);return [b];}));
 updateButtons();
}
function updateButtons(){const locked=!connected||pending||state.busy!==null;$('prev').disabled=selected===0;$('next').disabled=!state.original||selected===4||selected>=state.latest;$('latest').disabled=selected===state.latest;$('actions').hidden=selected===0;$('run').disabled=locked||!state.original;$('skip').disabled=locked||!state.original;$('newImage').disabled=locked;$('uploadButton').disabled=locked;const out=output(selected);$('download').classList.toggle('disabled',!out);$('download').setAttribute('aria-disabled',String(!out));if(out)$('download').href=imgurl(out)+'?download=1';else $('download').removeAttribute('href');$('enlargeAfter').disabled=!out;$('enlargeBefore').disabled=!state.original;}
const canvas=$('mask'),ctx=canvas.getContext('2d');
function fitMask(){if(canvas.hidden||!canvas.width)return;const b=$('beforePhoto').getBoundingClientRect();const scale=Math.min(b.width/canvas.width,b.height/canvas.height);canvas.style.width=canvas.width*scale+'px';canvas.style.height=canvas.height*scale+'px';}
function prepareMask(){const im=$('before');if(!im.complete||!im.naturalWidth||im.getAttribute('src')!==imgurl(input(1)))return;canvas.width=im.naturalWidth;canvas.height=im.naturalHeight;fitMask();const old=record(1)?.mask;if(old){const saved=new Image();const key=maskKey;saved.onload=()=>{if(maskKey!==key||selected!==1||drawing)return;const temp=document.createElement('canvas');temp.width=canvas.width;temp.height=canvas.height;const c=temp.getContext('2d');c.drawImage(saved,0,0);const pixels=c.getImageData(0,0,temp.width,temp.height);for(let i=0;i<pixels.data.length;i+=4){const a=pixels.data[i];pixels.data[i]=255;pixels.data[i+1]=40;pixels.data[i+2]=50;pixels.data[i+3]=a;}ctx.putImageData(pixels,0,0);};saved.src=imgurl(old);}}
$('before').onload=()=>{if(selected===1)prepareMask();};window.addEventListener('resize',fitMask);new ResizeObserver(fitMask).observe($('beforePhoto'));
function point(e){const r=canvas.getBoundingClientRect();return [(e.clientX-r.left)*canvas.width/r.width,(e.clientY-r.top)*canvas.height/r.height];}
function paint(e){const p=point(e);ctx.globalCompositeOperation=brushMode==='erase'?'destination-out':'source-over';ctx.strokeStyle=ctx.fillStyle='#ff2832';ctx.lineWidth=Number($('brushSize').value)*canvas.width/canvas.getBoundingClientRect().width;ctx.lineCap='round';ctx.lineJoin='round';ctx.beginPath();ctx.moveTo(...(previousPoint||p));ctx.lineTo(...p);ctx.stroke();ctx.beginPath();ctx.arc(...p,ctx.lineWidth/2,0,Math.PI*2);ctx.fill();previousPoint=p;}
canvas.onpointerdown=e=>{if(state.busy!==null||pending||!connected)return;drawing=true;previousPoint=null;canvas.setPointerCapture(e.pointerId);paint(e);};canvas.onpointermove=e=>{if(drawing)paint(e);};canvas.onpointerup=canvas.onpointercancel=()=>{drawing=false;previousPoint=null;};
function encodeMask(){const temp=document.createElement('canvas');temp.width=canvas.width;temp.height=canvas.height;const c=temp.getContext('2d');c.fillStyle='#000';c.fillRect(0,0,temp.width,temp.height);const pixels=ctx.getImageData(0,0,canvas.width,canvas.height);let painted=false;for(let i=0;i<pixels.data.length;i+=4){const a=pixels.data[i+3];painted ||= a>0;pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=a;pixels.data[i+3]=255;}if(!painted)throw Error('Paint a removal mask first.');c.putImageData(pixels,0,0);return new Promise((resolve,reject)=>temp.toBlob(blob=>blob?resolve(blob):reject(Error('Cannot encode mask.')),'image/png'));}
$('run').onclick=async()=>{const n=selected, data=new FormData();data.append('options',JSON.stringify(readOptions()));try{if(n===1){pending=true;updateButtons();data.append('mask',await encodeMask(),'mask.png');}await api('/run/'+n,data);}catch(e){$('notice').textContent=e.message;$('notice').className='error';}finally{pending=false;updateButtons();}};
$('skip').onclick=async()=>{const n=selected;if(await api('/skip/'+n,'{}'))select(Math.min(4,n+1));};
$('prev').onclick=()=>select(selected-1);$('next').onclick=()=>select(selected+1);$('latest').onclick=()=>select(state.latest);$('reference').onchange=render;
function choose(){if(state.original&&!confirm('Start a new image? This will replace the current editing session.'))return;$('file').click();}
$('newImage').onclick=$('uploadButton').onclick=choose;
$('file').onchange=()=>{const f=$('file').files[0];if(f){const data=new FormData();data.append('image',f);api('/upload',data);}$('file').value='';};
const viewport=$('zoomViewport'),large=$('largeImage'),zoom=$('zoom');
function resizeZoom(){if(!large.naturalWidth)return;const fit=Math.min(viewport.clientWidth/large.naturalWidth,viewport.clientHeight/large.naturalHeight,1);large.style.width=Math.round(large.naturalWidth*fit*Number(zoom.value))+'px';$('zoomValue').textContent=Math.round(Number(zoom.value)*100)+'%';}
function enlarge(im){if(im.hidden)return;zoom.value=1;$('lightbox').showModal();large.src=im.src;resizeZoom();viewport.scrollTop=viewport.scrollLeft=0;}
large.onload=resizeZoom;zoom.oninput=resizeZoom;window.addEventListener('resize',resizeZoom);
let drag=null;viewport.onpointerdown=e=>{if(e.button!==0)return;drag=[e.clientX,e.clientY,viewport.scrollLeft,viewport.scrollTop];viewport.setPointerCapture(e.pointerId);};viewport.onpointermove=e=>{if(drag){viewport.scrollLeft=drag[2]+drag[0]-e.clientX;viewport.scrollTop=drag[3]+drag[1]-e.clientY;}};viewport.onpointerup=viewport.onpointercancel=()=>{drag=null;};
$('enlargeBefore').onclick=()=>enlarge($('before'));
$('before').onclick=()=>enlarge($('before'));$('after').onclick=$('enlargeAfter').onclick=()=>enlarge($('after'));$('closeLightbox').onclick=()=>$('lightbox').close();
render();fetch('/state').then(r=>r.json()).then(setState).catch(()=>{}).finally(connect);
