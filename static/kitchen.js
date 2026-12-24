const one=s=>document.querySelector(s), all=s=>document.querySelectorAll(s)
function page(){
 const hash=location.hash||'#today'
 all('nav a').forEach(a=>a.hash===hash?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'))
 window.scrollTo(0,0)
}
onhashchange=page
page()
const products=all('#stock details[data-date]')
const search=one('#stock input[type=search]'), empty=one('#empty')
function filter(){
 const query=search.value.trim().toLowerCase()
 products.forEach(d=>d.hidden=(!query&&!empty.checked&&d.hasAttribute('data-empty'))||!(d.dataset.codes+' '+d.querySelector('summary').textContent).toLowerCase().includes(query))
}
search.oninput=filter
if(empty){empty.onchange=filter;filter()}
products.forEach(d=>{
 if(Date.parse(d.dataset.date)<Date.now()+86400000*2)d.querySelector('summary>small').classList.add('warn')
})
all('form').forEach(f=>{
 if(['archive','remove_shop','delete_recipe'].includes(f.elements.op.value))f.onsubmit=()=>confirm('Remove this item?')
})
const dlg=one('dialog'), clock=one('#clock'), mins=one('#mins'), start=one('#start')
let end=0,left=0
function show(n){clock.textContent=Math.floor(n/60)+':'+String(n%60).padStart(2,'0')}
one('#cook')?.addEventListener('click',()=>dlg.showModal())
one('#closeTimer').onclick=()=>dlg.close()
one('#reset').onclick=mins.oninput=()=>{end=left=0;mins.disabled=false;show(+mins.value*60);start.textContent='Start'}
start.onclick=()=>{
 if(end){left=Math.max(1,Math.ceil((end-Date.now())/1000));end=0;start.textContent='Resume';return}
 if(!mins.value||!mins.reportValidity())return
 end=Date.now()+(left||+mins.value*60)*1000;mins.disabled=true;start.textContent='Pause'
}
setInterval(()=>{
 if(!end)return
 const n=Math.ceil((end-Date.now())/1000)
 if(n>0)show(n)
 else{one('#reset').click();clock.textContent='Time’s up!';if(!dlg.open)dlg.showModal()}
},250)
one('#receipt')?.addEventListener('change',async e=>{
 const file=e.target.files[0]
 if(file && file.size<90000) one('[name=lines]').value=await file.text()
 else alert('Choose a CSV under 90 KB')
})
const scan=one('#scan'),video=one('#camera')
if(scan && window.BarcodeDetector && navigator.mediaDevices){
 scan.hidden=false
 scan.onclick=async()=>{
  let stream
  try{
   const detector=new BarcodeDetector({formats:['ean_13','ean_8','upc_a','upc_e']})
   scan.disabled=true
   stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}})
   video.srcObject=stream; video.hidden=false; await video.play()
   for(let i=0;i<60 && location.hash==='#stock';i++){
    const [code]=await detector.detect(video)
    if(code){search.value=code.rawValue;filter();one('#scanstatus').textContent='Scanned '+code.rawValue;return}
    await new Promise(done=>setTimeout(done,200))
   }
   one('#scanstatus').textContent='No code read. Type the number instead.'
  }catch{one('#scanstatus').textContent='Camera unavailable. Type the number instead.'}
  finally{stream?.getTracks().forEach(t=>t.stop());video.hidden=true;scan.disabled=false}
 }
}
