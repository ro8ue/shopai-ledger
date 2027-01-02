/* Stillprice live calculator. Port of calc.py; keep in sync. Data: window.SP_APPS (from data/apps.json at build). */
(function(){
function m(x){var s=x.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});return '$'+(s.slice(-3)=='.00'?s.slice(0,-3):s);}
function n(x){return x.toLocaleString('en-US');}
function cheapest(o){o=o.filter(function(a){return a.total!==null});return o.reduce(function(a,b){return b.total<a.total?b:a});}
var pl=function(k,w){return k>1?w+'s':w;};
var M={
gorgias:function(p,conv,seats,ai){var opts=p.plans.map(function(r){var name=r[0],base=r[1],tix=r[2],over=r[3],inc=r[4];var et=Math.max(0,conv-tix),ea=Math.max(0,ai-inc);var t=base+et*over+ea*p.ai_unit;
 return {total:t,base:base,extra:et*over+ea*p.ai_unit,extraLabel:'AI + ticket overage',plan:name,math:[name+' plan '+m(base)+'/mo (includes '+n(tix)+' tickets, '+inc+' AI interactions)','Tickets: '+n(conv)+' (AI handled ones count as tickets too) → '+n(et)+' over × '+m(over)+' = '+m(et*over),'AI interactions: '+n(ai)+' − '+inc+' included = '+n(ea)+' × '+m(p.ai_unit)+' = '+m(ea*p.ai_unit)]};});
 var o=cheapest(opts);o.math.push('Cheapest plan at this size: '+o.plan+' = '+m(o.total)+'/mo. If AI goes over your committed allowance, Gorgias lists '+m(p.ai_overage_note)+' per interaction.');return o;},
tidio:function(p,conv,seats,ai){for(var i=0;i<p.shared.length;i++){var r=p.shared[i];if(conv<=r[0])return {total:r[1],base:r[1],extra:0,extraLabel:'Included in shared quota',plan:r[2]+' ('+n(r[0])+' conversations)',math:['Lyro and your team share one quota: all '+n(conv)+' conversations count, AI and human together','Smallest quota that fits: '+n(r[0])+' conversations on '+r[2]+' → '+m(r[1])+'/mo (monthly billing; annual billing is 2 months free)','Total '+m(r[1])+'/mo']};}
 var t=p.shared[p.shared.length-1];return {total:null,base:null,extra:null,extraLabel:'Quote only',plan:'Plus (quote)',math:['Needs about '+n(conv)+' conversations a month, AI and human together.',"Tidio's public quotas stop at "+n(t[0])+' conversations ('+m(t[1])+'/mo). Above that, Plus is from '+m(p.plus_from)+'/mo plus usage, and the usage rates are not public. Not public, check site.']};},
intercom:function(p,conv,seats,ai){var s=seats*p.seat,f=ai*p.fin;return {total:s+f,base:s,extra:f,extraLabel:'Fin AI outcomes ('+n(ai)+' × '+m(p.fin)+')',plan:'Essential × '+seats+' '+pl(seats,'seat')+' + Fin',math:['Seats: '+seats+' × '+m(p.seat)+' (monthly) = '+m(s),'Fin outcomes: '+n(ai)+' × '+m(p.fin)+' = '+m(f),'Total '+m(s+f)+'/mo. Outcomes can exceed full resolutions, since a handoff via a Fin workflow also counts.']};},
zendesk:function(p,conv,seats,ai){var s=seats*p.seat,inc=seats*p.incl_per_seat,ex=Math.max(0,ai-inc),u=ex*p.payg;return {total:s+u,base:s,extra:u,extraLabel:'AI resolutions ('+n(ex)+' over × '+m(p.payg)+')',plan:'Suite Team × '+seats+' + pay as you go resolutions',math:['Seats: '+seats+' × '+m(p.seat)+' (monthly) = '+m(s),'Automated resolutions: '+n(ai)+' − '+inc+' included = '+n(ex)+' × '+m(p.payg)+' = '+m(u),'Total '+m(s+u)+'/mo. With committed resolutions at '+m(p.committed)+': '+m(s+ex*p.committed)+'/mo.']};},
hubspot:function(p,conv,seats,ai){var s=seats*p.seat,ex=Math.max(0,ai-p.incl_res),u=ex*p.unit;return {total:s+u,base:s,extra:u,extraLabel:'AI resolutions (+'+m(p.onboarding)+' onboarding)',plan:'Professional × '+seats+' '+pl(seats,'seat'),math:['Seats: '+seats+' × '+m(p.seat)+' (monthly) = '+m(s),'Resolutions: '+n(ai)+' − ~'+p.incl_res+' covered by 3,000 included credits = '+n(ex)+' × '+m(p.unit)+' = '+m(u),'Total '+m(s+u)+'/mo, plus '+m(p.onboarding)+' one time onboarding.']};},
free:function(){return {total:0,base:0,extra:0,extraLabel:'No usage fee listed',plan:'Free',math:['Free app, no usage fee listed. $0/mo.']};},
richpanel:function(p,conv,seats,ai){var s=seats*p.seat,use=conv*p.per_conv,a=Math.max(p.ai_min,use);return {total:s+a,base:s,extra:a,extraLabel:'AI meter (min '+m(p.ai_min)+'/mo)',plan:seats+' helpdesk '+pl(seats,'seat')+' + AI meter',math:['Seats: '+seats+' × '+m(p.seat)+' (monthly) = '+m(s),'AI: '+n(conv)+' AI handled conversations × ~'+m(p.per_conv)+' = '+m(use)+'; minimum '+m(p.ai_min)+' → '+m(a),'Total ≈ '+m(s+a)+'/mo (approximate: AI cost depends on tokens).']};},
reamaze:function(p,conv,seats,ai){var s=seats*p.seat,inc=seats*p.incl_per_seat,ex=Math.max(0,ai-inc),u=ex*p.unit;return {total:s+u,base:s,extra:u,extraLabel:'AI resolutions ('+n(ex)+' over)',plan:'Basic × '+seats+' '+pl(seats,'user'),math:['Users: '+seats+' × '+m(p.seat)+' = '+m(s),'AI resolutions: '+n(ai)+' − '+inc+' included = '+n(ex)+' × '+m(p.unit)+' = '+m(u),'Total '+m(s+u)+'/mo']};},
freshdesk:function(p,conv,seats,ai){var s=seats*p.seat,k=Math.ceil(conv/p.pack_size),u=k*p.pack;return {total:s+u,base:s,extra:u,extraLabel:'AI session packs ('+k+' × '+m(p.pack)+')',plan:'Growth × '+seats+' (annual) + session packs',math:['Seats: '+seats+' × '+m(p.seat)+' (annual billing) = '+m(s),'AI sessions: '+n(conv)+' AI handled conversations → '+k+' packs × '+m(p.pack)+' = '+m(u),'Total '+m(s+u)+'/mo']};},
zipchat:function(p,conv){for(var i=0;i<p.plans.length;i++){var r=p.plans[i];if(conv<=r[2])return {total:r[1],base:r[1],extra:0,extraLabel:'Flat tier (no overage line)',plan:r[0],math:[n(conv)+' conversations fits '+r[0]+' (~'+n(r[2])+' conversations) → '+m(r[1])+'/mo (monthly billing)']};}
 return {total:p.scale_plus_annual,base:p.scale_plus_annual,extra:0,extraLabel:'Annual tier (monthly not public)',plan:'Scale Plus (annual)',math:[n(conv)+' conversations exceeds Scale (~2,500). Scale Plus covers ~6,000 → '+m(p.scale_plus_annual)+'/mo billed annually (monthly billing price not public).']};},
siena:function(p,conv,seats,ai){if(p.platform==null)return {total:null,base:null,extra:null,extraLabel:'Quote only',plan:'Quote only',math:['Siena no longer publishes prices. Its pricing page is a quote form (Siena OS per ticket, your agents, deployment), with no dollar figures. Not public, check site.']};var u=ai*p.unit;return {total:p.platform+u,base:p.platform,extra:u,extraLabel:'Automated tickets',plan:'Platform + automation pack',math:['Platform fee '+m(p.platform),'Automated tickets: '+n(ai)+' × '+m(p.unit)+' = '+m(u),'Total '+m(p.platform+u)+'/mo + support and implementation (not public)']};},
chatty:function(p,conv){var opts=p.plans.map(function(r){var ex=Math.max(0,conv-r[2]),t=r[1]+ex*p.unit;return {total:t,base:r[1],extra:ex*p.unit,extraLabel:'Extra AI conversations ('+n(ex)+')',plan:r[0],math:[r[0]+' '+m(r[1])+' includes '+n(r[2])+' AI conversations; '+n(ex)+' extra × '+m(p.unit)+' = '+m(ex*p.unit)+' → '+m(t)]};});
 var o=cheapest(opts);o.math.push('Cheapest plan at this size: '+o.plan+' = '+m(o.total)+'/mo');return o;},
helpcenter:function(p,conv){var opts=p.plans.map(function(r){var ex=Math.max(0,conv-r[2]),t=r[1]+ex*r[3];return {total:t,base:r[1],extra:ex*r[3],extraLabel:'Extra tickets ('+n(ex)+')',plan:r[0],math:[r[0]+' '+m(r[1])+' includes '+n(r[2])+' tickets; '+n(ex)+' extra × '+m(r[3])+' = '+m(ex*r[3])+' → '+m(t)]};});
 var o=cheapest(opts);o.math.push('Cheapest plan at this size: '+o.plan+' = '+m(o.total)+'/mo (no AI agent, AI FAQs only)');return o;},
aide:function(p,conv){var opts=[];for(var i=0;i<p.plans.length;i++){var r=p.plans[i],name=r[0],price=r[1],included=r[2],overRate=r[3]||0,overCap=r[4]||0,extra=Math.max(0,conv-included),extraCost=extra*overRate;if(extra===0){opts.push({total:price,base:price,extra:0,extraLabel:'Included AI replies',plan:name,math:[n(conv)+' conversations, assuming at least one AI reply each, fits '+name+' ('+n(included)+' AI replies/mo included) → '+m(price)+'/mo (monthly billing, no seat fees)']});continue;}if(!overRate||extraCost>overCap+1e-9)continue;var t=price+extraCost;opts.push({total:t,base:price,extra:extraCost,extraLabel:'Extra AI replies ('+n(extra)+')',plan:name,math:[name+' '+m(price)+'/mo includes '+n(included)+' AI replies',n(conv)+' conversations, assuming at least one AI reply each → '+n(extra)+' extra × '+m(overRate)+' = '+m(extraCost),'Total '+m(price)+' + '+m(extraCost)+' = '+m(t)+'/mo (monthly billing, no seat fees). Extra replies cap at '+m(overCap)+'/mo, then AI pauses.']});}if(!opts.length)return {total:null,base:null,extra:null,extraLabel:'Above published caps',plan:'Above published paid caps',math:['This many AI replies is above the published paid plans and their extra reply caps.']};var o=cheapest(opts);if(opts.length>1)o.math.push('Cheapest plan at this size: '+o.plan+' = '+m(o.total)+'/mo');return o;},
merrows:function(p,conv){var opts=[];for(var i=0;i<p.plans.length;i++){var r=p.plans[i],name=r[0],price=r[1],included=r[2],overRate=r[3]||0,extra=Math.max(0,conv-included);if(extra===0){opts.push({total:price,base:price,extra:0,extraLabel:'Included credits',plan:name,math:[n(conv)+' chat or email conversations at 1 credit each = '+n(conv)+' credits, which fits '+name+' ('+n(included)+' credits/mo included) → '+m(price)+'/mo (monthly billing, no seat fees, chat and email only)']});continue;}if(!overRate)continue;var ec=extra*overRate,t=price+ec;opts.push({total:t,base:price,extra:ec,extraLabel:'Extra credits ('+n(extra)+')',plan:name,math:[name+' '+m(price)+'/mo includes '+n(included)+' credits',n(conv)+' chat or email conversations at 1 credit each = '+n(conv)+' credits → '+n(extra)+' extra × '+m(overRate)+' = '+m(ec),'Total '+m(price)+' + '+m(ec)+' = '+m(t)+'/mo (monthly billing, no seat fees, chat and email only).']});}if(!opts.length)return {total:null,base:null,extra:null,extraLabel:'Above published plans',plan:'Above published paid plans',math:['This volume is above the published paid plans. Enterprise is quoted.']};var o=cheapest(opts);if(opts.length>1)o.math.push('Cheapest plan at this size: '+o.plan+' = '+m(o.total)+'/mo');return o;},
dori:function(p,conv){var ratio=p.replies_per_chat,rep=Math.round(conv*ratio*1e6)/1e6,rt=n(rep),lead=n(conv)+' conversations × '+ratio+' AI replies per chat (Dori\'s published average) = '+rt+' AI replies';for(var i=0;i<p.plans.length;i++){var r=p.plans[i];if(rep<=r[2])return {total:r[1],base:r[1],extra:0,extraLabel:'Flat plan (no overage)',plan:r[0],math:[lead,rt+' AI replies fits '+r[0]+' ('+n(r[2])+' AI replies/mo included) → '+m(r[1])+'/mo (monthly billing, flat plan, no overage, no seat fees)']};}var top=p.plans[p.plans.length-1];return {total:null,base:null,extra:null,extraLabel:'Custom price',plan:'Enterprise (custom)',math:[lead+', above '+top[0]+' ('+n(top[2])+' AI replies/mo). Enterprise is a custom flat price. Not public, check site.']};},
spur:function(p,conv,seats){var opts=[];for(var i=0;i<p.plans.length;i++){var r=p.plans[i],name=r[0],price=r[1],included=r[2],inclSeats=r[3],missing=Math.max(0,conv-included),packs=Math.ceil(missing/p.credit_pack);if(packs>p.max_packs)continue;var disc=0;for(var j=0;j<p.bulk_discounts.length;j++){if(packs>=p.bulk_discounts[j][0]){disc=p.bulk_discounts[j][1];break;}}var cc=Math.round((packs*p.credit_pack_price*(1-disc)+1e-9)*100)/100,es=Math.max(0,seats-inclSeats),sc=es*p.extra_seat,t=Math.round((price+cc+sc)*100)/100;var lines=[name+' '+m(price)+'/mo includes '+n(included)+' AI credits and '+inclSeats+' user seats',n(conv)+' conversations × 1 AI reply = '+n(conv)+' AI credits; AI actions and images not included'];lines.push(packs?n(missing)+' credits over → '+n(packs)+' pack'+(packs===1?'':'s')+' of '+n(p.credit_pack)+' × '+m(p.credit_pack_price)+(disc?' less '+Math.round(disc*100)+'% bulk discount':'')+' = '+m(cc):'Fits the included monthly AI credits');lines.push(es?'Extra user seats: '+es+' × '+m(p.extra_seat)+' = '+m(sc):seats+' user seat'+(seats===1?'':'s')+': included');lines.push('Total '+m(t)+'/mo (monthly billing, excludes WhatsApp message charges)');opts.push({total:t,base:price,extra:Math.round((cc+sc)*100)/100,extraLabel:'Extra AI credits and user seats',plan:name,math:lines});}if(!opts.length)return {total:null,base:null,extra:null,extraLabel:'Not confirmed',plan:'Above published credit calculator',math:[n(conv)+' conversations need more extra AI credits than Spur\'s published calculator shows (up to '+n(p.max_packs*p.credit_pack)+'). Not confirmed, check site.']};var o=cheapest(opts);o.math.push('Cheapest plan at this size: '+o.plan+', for '+m(o.total)+'/mo in total');return o;},
vosaire:function(p,conv){var ratio=p.replies_per_chat,rep=Math.round(conv*ratio*1e6)/1e6,rt=n(rep),lead=n(conv)+' conversations × '+ratio+' AI replies per conversation (Stillprice assumption for every conversation) = '+rt+' AI replies';for(var i=0;i<p.plans.length;i++){var r=p.plans[i];if(rep<=r[2])return {total:r[1],base:r[1],extra:0,extraLabel:'Included AI replies',plan:r[0],math:[lead,rt+' AI replies fits '+r[0]+' ('+n(r[2])+' AI replies/mo included) → '+m(r[1])+'/mo (monthly billing, plan price only, no seat fees; excludes Meta\'s WhatsApp fees)']};}var top=p.plans[p.plans.length-1];return {total:null,base:null,extra:null,extraLabel:'Not confirmed',plan:'Above published plans',math:[lead+', above '+top[0]+' ('+n(top[2])+' AI replies/mo). According to Vosaire\'s team, Pro is Vosaire\'s largest Shopify plan today.']};}
};
function run(conv,seats,rate){var ai=Math.floor(conv*rate+1e-9);return window.SP_APPS.map(function(a){var r=M[a.model](a.params,conv,seats,ai);r.app=a;return r;})
 .sort(function(x,y){if(x.total===null)return 1;if(y.total===null)return -1;return x.total-y.total;});}
window.SPCalc={run:run,m:m};
if(typeof document==='undefined')return;
var KEY='sp_calc_unlocked',$=function(i){return document.getElementById(i)};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]});}
var used=false,lastState=null;
function buildReceiptSpec(state){
 var sel=$('rc-app');
 var slug=sel&&sel.value?sel.value:'gorgias';
 var paid=state.paid;
 var chosen=null;
 for(var i=0;i<paid.length;i++){if(paid[i].app.slug===slug){chosen=paid[i];break;}}
 if(!chosen)chosen=paid[paid.length-1];
 var top=paid[0];
 if(top.app.slug===chosen.app.slug&&paid.length>1)top=paid[1];
 var diff=chosen.total-top.total;
 var baseAmt=chosen.base!==null&&chosen.base!==undefined?chosen.base:chosen.total;
 var overAmt=chosen.extra!==null&&chosen.extra!==undefined?chosen.extra:Math.max(0,chosen.total-baseAmt);
 var aiCnt=Math.floor(state.conv*state.rate+1e-9);
 var inputsLine=n(state.conv)+' conversations/mo · '+state.seats+' '+pl(state.seats,'seat')+' · '+Math.round(state.rate*100)+'% AI ('+n(aiCnt)+' AI)';
 var savingsBadge=diff>0?('Saves '+m(diff)+'/mo vs '+chosen.app.name.split(' (')[0]):(diff<0?(chosen.app.name.split(' (')[0]+' is '+m(-diff)+'/mo lower'):'Same estimated monthly cost');
 var shareText=chosen.app.name+' ('+chosen.plan+'): '+m(baseAmt)+'/mo base'+(overAmt>0?' + '+m(overAmt)+' '+chosen.extraLabel.toLowerCase():'')+' -> '+m(chosen.total)+'/mo real bill at '+inputsLine+'. Lowest paid alternative: '+top.app.name+' at '+m(top.total)+'/mo. Calculated on https://stillprice.com/free-calculator';
 return {
  calculator:'free-calculator',
  trackApp:chosen.app.slug,
  filename:'stillprice-'+chosen.app.slug+'-receipt-'+state.conv+'conv',
  title:'Shopify AI Support Real Bill Receipt',
  inputsLine:inputsLine,
  primaryLabel:'Selected app · '+chosen.plan,
  primaryApp:chosen.app.name,
  baseLabel:'Base / list plan',
  baseAmount:m(baseAmt)+'/mo',
  overageLabel:chosen.extraLabel||'AI / usage overage',
  overageAmount:(overAmt>0?'+':'')+m(overAmt)+'/mo',
  realTotal:m(chosen.total)+'/mo',
  primaryNote:'Checked '+chosen.app.checked+' · '+chosen.app.pricing_url.replace(/^https?:\/\//,''),
  compareLabel:'Lowest paid alternative',
  compareApp:top.app.name,
  compareTotal:m(top.total)+'/mo',
  comparePlan:top.plan,
  savingsBadge:savingsBadge,
  secondaryLine:'Most expensive listed: '+paid[paid.length-1].app.name+' ('+m(paid[paid.length-1].total)+'/mo). Shopify Inbox is $0/mo.',
  verifiedLine:'Verified vendor prices (USD, monthly unless noted) · checked '+chosen.app.checked,
  urlStamp:'stillprice.com/free-calculator',
  shareText:shareText
 };
}
function syncReceiptSelect(paid){
 var sel=$('rc-app'); if(!sel)return;
 var prev=sel.value||'gorgias';
 var opts=paid.slice().sort(function(a,b){return b.total-a.total;});
 sel.innerHTML=opts.map(function(r){return '<option value="'+esc(r.app.slug)+'">'+esc(r.app.name)+' ('+m(r.total)+'/mo)</option>';}).join('');
 var hasPrev=opts.some(function(r){return r.app.slug===prev;});
 sel.value=hasPrev?prev:(opts[0]?opts[0].app.slug:'');
}
function render(){var conv=Math.max(1,parseInt($('c-conv').value)||1),seats=Math.max(1,parseInt($('c-seats').value)||1),rate=Math.min(100,Math.max(0,parseInt($('c-rate').value)||0))/100;
 var res=run(conv,seats,rate),paid=res.filter(function(r){return r.total!==null&&r.app.model!=='free'});var top=paid[0];
 lastState={conv:conv,seats:seats,rate:rate,res:res,paid:paid};
 $('c-head').innerHTML='<p class=eyebrow style="margin:0 0 8px">Cheapest paid AI option at '+n(conv)+' conversations</p><p class=big>'+esc(top.app.name)+' <span>'+m(top.total)+'/mo</span></p><p class=muted style="margin:0">'+esc(top.plan)+'. Most expensive listed: '+esc(paid[paid.length-1].app.name)+' at '+m(paid[paid.length-1].total)+'/mo. Shopify Inbox is listed free, see the full list.</p>';
 syncReceiptSelect(paid);
 var rows=res.map(function(r){return '<details class=crow><summary><span class=cn>'+esc(r.app.name)+'</span><span class=cp>'+esc(r.plan)+'</span><b class=ct>'+(r.total===null?"<span class='tag np'>Not public</span>":m(r.total))+'</b></summary><ul>'+r.math.map(function(l){return '<li>'+esc(l)+'</li>'}).join('')+'</ul><p class=muted style="margin:6px 0 0;font-size:14px">How it bills: '+esc(r.app.ai_billing||'')+' <a href="'+esc(r.app.pricing_url)+'" rel=noopener target=_blank>Official pricing</a> · checked '+esc(r.app.checked)+'</p></details>';}).join('');
 $('c-rows').innerHTML=rows;
 if(!used){used=true;try{window.umami&&umami.track('calc-used')}catch(e){}}
}
function unlock(){document.body.classList.add('sp-unlocked');}
document.addEventListener('DOMContentLoaded',function(){
 ['c-conv','c-seats','c-rate'].forEach(function(i){$(i).addEventListener('input',function(){if(i=='c-conv')$('c-slide').value=$(i).value;render();});});
 $('c-slide').addEventListener('input',function(){$('c-conv').value=this.value;render();});
 var dl=$('rc-download'),cp=$('rc-copy'),msg=$('rc-msg');
 if(dl)dl.addEventListener('click',function(){if(lastState&&window.StillpriceReceipt)window.StillpriceReceipt.download(buildReceiptSpec(lastState));});
 if(cp)cp.addEventListener('click',function(){if(lastState&&window.StillpriceReceipt)window.StillpriceReceipt.copyText(buildReceiptSpec(lastState),msg);});
 try{if(localStorage.getItem(KEY))unlock();}catch(e){}
 $('c-form').addEventListener('submit',function(ev){ev.preventDefault();var em=$('c-email').value.trim();if(!/^[^s@]+@[^s@]+.[^s@]+$/.test(em)){$('c-err').textContent='Please enter a valid email.';return;}
  window.open('https://stillprice.substack.com/subscribe?email='+encodeURIComponent(em),'_blank','noopener');
  try{localStorage.setItem(KEY,'1')}catch(e){} try{window.umami&&umami.track('email-submitted')}catch(e){} unlock();});
 render();});
})();
if(typeof module!=='undefined')module.exports=null;
