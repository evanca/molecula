const $=id=>document.getElementById(id);
const cases=await fetch('/cases').then(r=>r.json());
let saved=(await fetch('/traces').then(r=>r.json())).records,index=0,points=[],photo=new Image(),started=performance.now(),dirty=false,busy=false;
for(const c of cases){const o=document.createElement('option');o.value=c.case-1;o.textContent=`${String(c.case).padStart(2,'0')} / ${cases.length}`;$('case').append(o);}
function setBusy(value){busy=value;for(const control of document.querySelectorAll('button,select,input,textarea'))control.disabled=value;$('canvas').setAttribute('aria-disabled',String(value));}
function draw(){
  const scale=Number($('zoom').value),canvas=$('canvas');canvas.width=photo.naturalWidth*scale;canvas.height=photo.naturalHeight*scale;
  const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;ctx.drawImage(photo,0,0,canvas.width,canvas.height);
  if(points.length){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo((x+.5)*scale,(y+.5)*scale):ctx.moveTo((x+.5)*scale,(y+.5)*scale));if(points.length>2)ctx.closePath();ctx.strokeStyle='#00ffbd';ctx.lineWidth=2;ctx.stroke();for(const [x,y] of points){ctx.beginPath();ctx.arc((x+.5)*scale,(y+.5)*scale,3,0,2*Math.PI);ctx.fillStyle='#00ffbd';ctx.fill();}}
  $('points').textContent=`${points.length} points`;
}
async function show(i,message=''){
  if(dirty&&!confirm('Discard unsaved changes on this photo?')){$('case').value=index;return;}
  index=(i+cases.length)%cases.length;$('case').value=index;const c=cases[index],r=saved[c.id];
  setBusy(true);points=r?.points.map(p=>[...p])??[];$('ambiguous').checked=r?.ambiguous??false;$('note').value=r?.note??'';$('details').open=false;
  $('status').textContent=message;$('saved').textContent=r?`Saved: ${r.status}${r.ambiguous?' · ambiguous':''}`:'Awaiting human review';
  $('progress').textContent=`${Object.keys(saved).length} / ${cases.length} reviewed`;$('caption').textContent=`Photo ${c.case} · ${c.width} × ${c.height} original pixels`;
  $('canvas').getContext('2d').clearRect(0,0,$('canvas').width,$('canvas').height);
  photo.src='/photo/'+c.id;
  try{await photo.decode();started=performance.now();dirty=false;draw();setBusy(false);}
  catch(error){$('status').textContent='Photo could not load. Use Previous or Next to try again.';for(const id of ['previous','next','case'])$(id).disabled=false;}
}
$('canvas').onclick=e=>{if(busy)return;const r=e.currentTarget.getBoundingClientRect();points.push([Math.max(0,Math.min(photo.naturalWidth-1,(e.clientX-r.left)/r.width*photo.naturalWidth)),Math.max(0,Math.min(photo.naturalHeight-1,(e.clientY-r.top)/r.height*photo.naturalHeight))]);dirty=true;draw();};
$('undo').onclick=()=>{points.pop();dirty=true;draw();};$('clear').onclick=()=>{points=[];dirty=true;draw();};$('zoom').oninput=draw;
$('previous').onclick=()=>show(index-1);$('next').onclick=()=>show(index+1);$('case').onchange=e=>show(Number(e.target.value));
for(const id of ['ambiguous','note'])$(id).oninput=()=>{dirty=true;};
async function save(status){
  if(busy)return;
  if(status==='traced'&&points.length<3){$('status').textContent='Add at least 3 outline points, or choose Unreadable.';return;}
  const payload={id:cases[index].id,status,points:status==='unreadable'?[]:points,ambiguous:$('ambiguous').checked,note:$('note').value.trim()||(status==='unreadable'?'Full edge is unclear (Unreadable selected by reviewer).':''),humanAttested:true,durationMs:Math.round(performance.now()-started)};
  setBusy(true);$('status').textContent='Saving…';
  try{
    const response=await fetch('/trace',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const result=await response.json();if(!response.ok)throw Error(result.error);
    saved[payload.id]=payload;dirty=false;
    const next=Array.from({length:cases.length},(_,offset)=>(index+offset+1)%cases.length).find(i=>!saved[cases[i].id]);
    await show(next??index,next===undefined?`All ${cases.length} photos reviewed. Saved locally.`:'Saved locally. Ready for the next outline.');
    if(next!==undefined)$('canvas').scrollIntoView({block:'start'});
  }catch(error){$('status').textContent=`Not saved: ${error.message}`;setBusy(false);}
}
$('save').onclick=()=>save('traced');$('unreadable').onclick=()=>save('unreadable');
await show(Math.max(0,cases.findIndex(c=>!saved[c.id])));
