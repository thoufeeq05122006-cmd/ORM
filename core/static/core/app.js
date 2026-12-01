function csrf(){return document.cookie.split('; ').find(r=>r.startsWith('csrftoken='))?.split('=')[1]||''}
function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2200)}
function setBadge(n){const b=document.getElementById('cart-badge');if(b)b.textContent=n}

async function post(url,body){
  return fetch(url,{method:'POST',headers:{'X-CSRFToken':csrf(),'Content-Type':'application/x-www-form-urlencoded'},body:body||''});
}

async function addToCart(id, name){
  let res=await post(`/api/cart/add/${id}/`);
  if(res.status===401){location.href='/login/?next='+location.pathname;return}
  if(res.status===409){
    if(!confirm('Your cart has items from another restaurant. Clear cart and add this item?'))return;
    res=await post(`/api/cart/add/${id}/`,'replace=1');
  }
  const d=await res.json();setBadge(d.count);toast(`${name} added to cart`);
}

async function updateCart(id, action){
  const d=await (await post(`/api/cart/update/${id}/${action}/`)).json();
  setBadge(d.count);
  if(d.count===0){location.reload();return}
  const q=document.getElementById('q'+id);
  if(q){ if(action==='remove'||!d.items[id]){document.getElementById('row'+id).remove()} else {q.textContent=d.items[id];document.getElementById('line'+id).textContent='₹'+d.line} }
  document.getElementById('subtotal').textContent='₹'+d.subtotal;
  document.getElementById('fee').textContent='₹'+d.fee;
  document.getElementById('total').textContent='₹'+d.total;
}

/* Live restaurant search / filter on home page */
const state={q:'',cuisine:'',veg:'',sort:''};
async function loadRestaurants(){
  const p=new URLSearchParams(state);
  const data=await (await fetch('/api/restaurants/?'+p)).json();
  const grid=document.getElementById('grid');
  if(!data.results.length){grid.innerHTML='<p class="muted">No restaurants found.</p>';return}
  grid.innerHTML=data.results.map(r=>`
    <a class="card" href="/restaurant/${r.id}/">
      <div class="img">${r.image?`<img src="${r.image}" style="width:100%;height:100%;object-fit:cover">`:'🍽️'}</div>
      <div class="body"><div style="display:flex;justify-content:space-between"><h3>${r.name}</h3>
      <span class="rating ${r.reviews?'':'none'}">${r.reviews?r.rating+' ★':'New'}</span></div>
      <div class="muted">${r.cuisine} ${r.veg?'· Pure Veg':''}</div>
      <div class="muted">${r.time} mins · ₹${r.fee} delivery ${r.open?'':'· <b style="color:#b3261e">Closed</b>'}</div></div></a>`).join('');
}
let timer;
document.addEventListener('DOMContentLoaded',()=>{
  const s=document.getElementById('search');
  if(!s)return;
  s.addEventListener('input',e=>{clearTimeout(timer);timer=setTimeout(()=>{state.q=e.target.value;loadRestaurants()},250)});
  document.querySelectorAll('[data-cuisine]').forEach(c=>c.addEventListener('click',()=>{
    const active=c.classList.contains('active');
    document.querySelectorAll('[data-cuisine]').forEach(x=>x.classList.remove('active'));
    state.cuisine=active?'':c.dataset.cuisine;if(!active)c.classList.add('active');loadRestaurants()}));
  document.getElementById('vegonly').addEventListener('click',e=>{
    e.target.classList.toggle('active');state.veg=e.target.classList.contains('active')?'1':'';loadRestaurants()});
  document.getElementById('sort').addEventListener('change',e=>{state.sort=e.target.value;loadRestaurants()});
});

/* Live order tracking */
function trackOrder(id){
  const steps=['PLACED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'];
  async function poll(){
    const d=await (await fetch(`/api/orders/${id}/status/`)).json();
    document.getElementById('bar').style.width=d.progress+'%';
    document.getElementById('status-label').textContent=d.label;
    steps.forEach((s,i)=>{const el=document.getElementById('s-'+s);if(el)el.style.color=steps.indexOf(d.status)>=i?'#e23744':''});
    if(d.status==='DELIVERED'||d.status==='CANCELLED')clearInterval(iv);
  }
  const iv=setInterval(poll,4000);poll();
}
