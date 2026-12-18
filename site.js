const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
const menu=$('.menu'), nav=$('nav');
function toggle(on){menu.setAttribute('aria-expanded',on);nav.classList.toggle('open',on)}
menu.onclick=()=>toggle(!nav.classList.contains('open'));
document.addEventListener('click',e=>{if(!menu.contains(e.target)) toggle(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggle(false)});
function highlight(){
 const sections=all('main section').filter(x=>x.getBoundingClientRect().top<135);
 for(const a of all('nav a'))a.classList.toggle('active',a.hash==='#'+sections.at(-1)?.id)
}
window.addEventListener('scroll',highlight,{passive:true}); highlight();
const papers=all('article'), year=$('select'), search=$('input'), more=$('#more');
for(const y of new Set(papers.map(p=>p.dataset.year)))year.add(new Option(y,y));
const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function show(expanded=false){
 const q=plain(search.value.trim());
 const matches=papers.filter(p=>(!year.value||p.dataset.year===year.value)&&plain(p.textContent+' '+p.querySelector('h3 a').href).includes(q));
 const limit=(expanded||q||year.value)?papers.length:5;
 papers.forEach(p=>p.hidden=true);
 matches.slice(0,limit).forEach(p=>p.hidden=false);
 $('#count').textContent=matches.length?Math.min(matches.length,limit)+' of '+matches.length+' publications':'No matches. Try a different title or year.';
 more.hidden=matches.length<=5||!!q||!!year.value;
 more.textContent=expanded?'Show fewer publications':'Show all '+matches.length+' publications';
 more.onclick=()=>{show(!expanded);if(expanded)$('#publications').scrollIntoView()}
}
search.oninput=year.onchange=()=>show();show();
all('[data-filter]').forEach(a=>a.onclick=()=>{search.value=a.dataset.filter;year.value='';show()});
const modal=$('dialog'), copy=$('#copy'), code=$('pre');
all('[data-bib]').forEach(b=>b.onclick=()=>{
 code.textContent=b.nextElementSibling.content.textContent;
 copy.textContent='Copy BibTeX';modal.showModal()
});
$('#close').onclick=()=>modal.close();
copy.onclick=async()=>{
 try{await navigator.clipboard.writeText(code.textContent);copy.textContent='Copied'}
 catch{getSelection().selectAllChildren(code);copy.textContent='Selected for manual copy'}
};
let lines='';
for(let i=0;i<41;i++){
 const t=i/40;
 const path='M-20 '+(570-120*t)+' C280 '+(570-540*t)+' 400 '+(80+470*t)+' 675 '+(238+92*t)+' S930 '+(120+210*t)+' 1060 '+(10+380*t);
 lines+='<path opacity=".29" stroke="#3aaba6" stroke-width=".85" d="'+path+'"/>';
}
$('.wave').innerHTML=lines;
for(const [i,t,r] of [[3,.33,4],[7,.41,3],[24,.34,4],[36,.44,3],[12,.9,5],[29,.87,3],[20,.95,3],[1,.72,4]]){
 const line=$('.wave').children[i],p=line.getPointAtLength(t*line.getTotalLength());
 const dot=document.createElementNS('http://www.w3.org/2000/svg','circle');
 for(const [key,val] of Object.entries({cx:p.x,cy:p.y,r,fill:'#279c97',stroke:'none',opacity:.7}))dot.setAttribute(key,val);
 $('.wave').appendChild(dot)
}
