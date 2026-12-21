(()=>{
const btn=document.querySelector('.menu-btn'),nav=document.querySelector('.navlinks');
if(btn&&nav)btn.addEventListener('click',()=>{const open=nav.classList.toggle('open');btn.setAttribute('aria-expanded',String(open));btn.textContent=open?'×':'☰'});
document.querySelectorAll('[data-year]').forEach(x=>x.textContent=new Date().getFullYear());
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{if(nav)nav.classList.remove('open')}));
const AI_HOSTS=['chatgpt.com','chat.openai.com','perplexity.ai','claude.ai','gemini.google.com','copilot.microsoft.com','you.com'];
const SEARCH_HOSTS=['google.','bing.com','search.yahoo.','duckduckgo.com','baidu.com','ecosia.org','yandex.'];
const hostOf=value=>{try{return value?new URL(value).hostname.toLowerCase():''}catch{return ''}};
const params=new URLSearchParams(location.search),rawRef=document.referrer||'',rawRefHost=hostOf(rawRef);
const refHost=(rawRefHost&&rawRefHost!==location.hostname&&!rawRefHost.endsWith('.'+location.hostname))?rawRefHost:'';
let ref='';try{if(refHost){const u=new URL(rawRef);ref=u.origin+u.pathname}}catch{}
const utm={source:params.get('utm_source')||'',medium:params.get('utm_medium')||'',campaign:params.get('utm_campaign')||'',term:params.get('utm_term')||'',content:params.get('utm_content')||''};
const explicitSource=(utm.source||'').toLowerCase();
const aiEvidence=AI_HOSTS.some(h=>refHost===h||refHost.endsWith('.'+h))||/(chatgpt|openai|perplexity|claude|gemini|copilot|you\.com)/i.test(explicitSource);
const searchEvidence=SEARCH_HOSTS.some(h=>refHost.includes(h))||(['organic','organic_search'].includes((utm.medium||'').toLowerCase()));
const channel=aiEvidence?'ai_referral':searchEvidence?'organic_search':(utm.source?'campaign':(refHost?'referral':'direct_or_unknown'));
const safeParams=new URLSearchParams();['utm_source','utm_medium','utm_campaign','utm_term','utm_content','model'].forEach(k=>{if(params.has(k))safeParams.set(k,params.get(k))});
const path=location.pathname+(safeParams.toString()?'?'+safeParams.toString():'');
const modelFromPath=()=>{const q=(params.get('model')||'').toUpperCase();if(['BG-200','WG-150','MS-01'].includes(q))return q;const m=location.pathname.match(/\/(bg-200|wg-150|ms-01)\.html$/i);return m?m[1].toUpperCase():''};
const model=modelFromPath();
let store=null;try{store=window.sessionStorage}catch{}
const read=k=>{try{return JSON.parse(store?.getItem(k)||'null')}catch{return null}};
const write=(k,v)=>{try{store?.setItem(k,JSON.stringify(v))}catch{}};
const touch={...utm,referrer:ref,referrer_host:refHost,channel,landing_page:path,source_model:model,at:new Date().toISOString()};
if(!read('benchora_first_touch'))write('benchora_first_touch',touch);
const last=read('benchora_last_touch');
if(utm.source||utm.medium||utm.campaign||refHost)write('benchora_last_touch',touch);
const first=read('benchora_first_touch')||touch,latest=read('benchora_last_touch')||touch;
const form=document.querySelector('form[name="contact"]');
if(form){
 const set=(name,value)=>{const el=form.elements.namedItem(name);if(el)el.value=String(value||'').slice(0,1000)};
 for(const key of ['source','medium','campaign','term','content'])set('first_touch_'+key,first[key]);
 set('first_touch_landing_page',first.landing_page);set('first_touch_referrer',first.referrer);
 set('last_touch_source',latest.source);set('last_touch_medium',latest.medium);set('last_touch_campaign',latest.campaign);set('last_touch_referrer',latest.referrer);
 set('attribution_channel',latest.channel);set('attribution_referrer_host',latest.referrer_host);set('source_model',first.source_model||model);set('current_page',location.pathname);
 const modelSelect=form.elements.namedItem('model');if(modelSelect&&params.get('model'))modelSelect.value=params.get('model');
}
})();
