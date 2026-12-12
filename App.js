const PRODUCTS=[
 {id:1,name:"Dog Training Blueprint",price:1000,emoji:"🐕",desc:"Full funnel + instant delivery"},
 {id:2,name:"Finance Blueprint",price:1000,emoji:"💰",desc:"Investing + business funnel"},
 {id:3,name:"Fitness Course",price:100,emoji:"🏋️",desc:"30-day video course"},
 {id:4,name:"Dog T-Shirt",price:30,emoji:"👕",desc:"Premium cotton tee"},
 {id:5,name:"Finance Course",price:100,emoji:"📈",desc:"Finance basics"},
 {id:6,name:"Fitness Blueprint",price:1000,emoji:"🔥",desc:"Fitness business blueprint"},
];
let cart=[],current=null;
function render(){document.getElementById('products').innerHTML=PRODUCTS.map(p=>`<div class="card"><div style="font-size:40px">${p.emoji}</div><h3>${p.name}</h3><p>${p.desc}</p><b>$${p.price}</b><br><button onclick="buyNow(${p.id})">Buy Now — Paystack</button></div>`).join('')}
function buyNow(id){current=PRODUCTS.find(p=>p.id===id);document.getElementById('ckTitle').innerText="Checkout — "+current.name;document.getElementById('ckSplit').innerText=`Price $${current.price} — Split: HQ 30% $${Math.round(current.price*0.3)} to PROVIDUS 9608194562 | Seller 70% $${current.price-Math.round(current.price*0.3)} to Seller Personal Account. 10% Reserve held by Paystack 7 days.`;document.getElementById('modal').style.display='flex'}
function payNow(){let e=document.getElementById('buyerEmail').value;if(!e.includes('@')){alert("Enter valid email");return}document.getElementById('payResult').innerText="Calling backend /api/paystack/initiate — In LIVE mode this opens Paystack Checkout with Split.";fetch('/api/paystack/initiate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({product:current.name,amount:current.price,email:e})}).catch(()=>{})}
function closeModal(){document.getElementById('modal').style.display='none'}
function becomeSeller(){alert("1. Create Paystack Subaccount with YOUR bank + BVN 2. Pick V16 3. FactoryOS posts 10 products 4. Share link, get paid to YOUR account")}
render();
