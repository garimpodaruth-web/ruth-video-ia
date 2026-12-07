'use strict';
const CATEGORIES=['Todos','Beleza','Cozinha','Organização','Decoração','Moda','Acessórios','Limpeza','Cama e banho','Utilidades'];
const ICONS={'Beleza':'✧','Cozinha':'♨','Organização':'▤','Decoração':'✳','Moda':'♡','Acessórios':'◇','Limpeza':'✦','Cama e banho':'▧','Utilidades':'⊞'};
const HOSTS={'TikTok Shop':['tiktok.com'],'Shopee':['shopee.com.br','shope.ee'],'Amazon':['amazon.com.br','amzn.to']};
const norm=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function safeLink(value,platform){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&HOSTS[platform]?.some(h=>u.hostname===h||u.hostname.endsWith('.'+h))?u.href:null}catch{return null}}
function clean(data){if(!Array.isArray(data?.products))throw Error('Catálogo inválido');const seen=new Set();return data.products.flatMap(p=>{if(!p||typeof p.id!=='string'||!p.id.trim()||seen.has(p.id)||typeof p.name!=='string'||!p.name.trim()||!Object.hasOwn(HOSTS,p.platform)||!CATEGORIES.includes(p.category)||p.category==='Todos')return [];const url=safeLink(p.url,p.platform);if(!url)return [];seen.add(p.id);return [{id:p.id,name:p.name,platform:p.platform,category:p.category,url}]})}
function filterProducts(items,q,cat,platform){const terms=norm(q).split(/\s+/).filter(Boolean);return items.filter(p=>(cat==='Todos'||p.category===cat)&&(!platform||p.platform===platform)&&terms.every(t=>norm([p.name,p.category,p.platform,p.id].join(' ')).includes(t)))}
if(typeof module!=='undefined')module.exports={safeLink,clean,filterProducts};
if(typeof document!=='undefined'){
const $=id=>document.getElementById(id),query=$('query'),platform=$('platform'),chips=$('categories'),list=$('products'),status=$('status'),count=$('count');let items=[],category='Todos',loaded=false,error=false;
function el(tag,cls,txt){const node=document.createElement(tag);if(cls)node.className=cls;if(txt!=null)node.textContent=txt;return node}
const PHOTOS=Object.freeze({'TT-20261206-01':'images/kit-semelle.webp','TT-20261206-02':'images/cortina-led.jpg'});
function productArt(p){
 const art=el('div','art');
 function fallback(){art.classList.remove('photo');art.setAttribute('aria-hidden','true');art.replaceChildren(document.createTextNode(ICONS[p.category]||'♡'),el('small','','Ilustração da categoria'))}
 if(!Object.hasOwn(PHOTOS,p.id)){fallback();return art}
 art.classList.add('photo');
 const img=el('img','product-photo');img.alt=p.name;img.loading='lazy';img.decoding='async';img.addEventListener('error',fallback,{once:true});img.src=PHOTOS[p.id];art.append(img);return art;
}
function render(){const matches=filterProducts(items,query.value,category,platform.value);list.replaceChildren();count.textContent=loaded&&!error?matches.length+' '+(matches.length===1?'achadinho':'achadinhos'):'';status.hidden=matches.length>0;status.textContent=error?'Não foi possível carregar as ofertas. Tente atualizar a página.':!loaded?'Carregando a vitrine…':items.length===0?'Nossa vitrine está sendo preparada. Em breve, novos achadinhos com links verificados!':'Nenhum achadinho encontrado. Tente outra busca ou categoria.';for(const p of matches){const card=el('article','product');const art=productArt(p);card.append(art,el('div','meta',p.platform+' · '+p.category),el('h3','',p.name),el('p','meta','Código '+p.id),el('p','','Confira preço e disponibilidade na loja.'));const a=el('a','offer','Ver oferta ↗');a.href=p.url;a.target='_blank';a.rel='sponsored nofollow noopener noreferrer';a.setAttribute('aria-label','Ver oferta de '+p.name+' na '+p.platform);card.append(a);list.append(card)}}
for(const c of CATEGORIES){const b=el('button','',c);b.type='button';b.setAttribute('aria-pressed',String(c===category));b.addEventListener('click',()=>{category=c;for(const other of chips.children)other.setAttribute('aria-pressed',String(other===b));render()});chips.append(b)}
query.addEventListener('input',render);platform.addEventListener('change',render);render();fetch('catalog.json',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json()}).then(d=>{items=clean(d);loaded=true;render()}).catch(()=>{error=true;render()});
}