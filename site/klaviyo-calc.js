(function(){
function $(id){return document.getElementById(id);}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function em(x){
  if(x===null||x===undefined)return 'Not public';
  var r=Math.round(x*100)/100;
  if(Math.abs(r-Math.round(r))<1e-9)return '$'+Math.round(r).toLocaleString('en-US');
  return '$'+r.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
}
function n(x){return Math.round(x).toLocaleString('en-US');}

function kSms(K, texts, ratio){
  if(texts<=0)return {cost:0, credits:0, cap:0, note:'No SMS selected ($5 of mobile messages included in paid Email plan).'};
  var need=Math.ceil(texts*ratio);
  var tiers=K.sms_spend_tiers_used.concat(K.sms_spend_examples.map(function(x){return [x[1],x[0]];}));
  tiers.sort(function(a,b){return a[0]-b[0];});
  for(var i=0;i<tiers.length;i++){
    if(tiers[i][0]>=need){
      return {cost:tiers[i][1], credits:need, cap:tiers[i][0], note:n(texts)+' US texts × '+ratio+' = '+n(need)+' credits → '+em(tiers[i][1])+'/mo spend tier (up to '+n(tiers[i][0])+' credits, carrier fees included).'};
    }
  }
  return {cost:null, credits:need, cap:null, note:n(texts)+' US texts × '+ratio+' = '+n(need)+' credits, above the highest verified spend tier we track ('+n(tiers[tiers.length-1][0])+' credits). Check Klaviyo\x27s official calculator.'};
}

function oTier(O, contacts){
  var best=O.tiers_used[0];
  for(var i=0;i<O.tiers_used.length;i++){
    if(O.tiers_used[i][0]<=contacts)best=O.tiers_used[i];
  }
  return best;
}

function oSms(O, texts){
  if(texts<=0)return {cost:0, rate:0, note:'No SMS selected.'};
  var rate=O.sms_rates[0][1];
  for(var step=0;step<4;step++){
    var spend=texts*rate;
    var nr=O.sms_rates[0][1];
    for(var i=0;i<O.sms_rates.length;i++){
      if(spend>=O.sms_rates[i][0])nr=O.sms_rates[i][1];
    }
    rate=nr;
  }
  var raw=texts*rate;
  return {cost:Math.round(raw), raw:raw, rate:rate, note:n(texts)+' US texts × $'+rate+' = '+em(raw)+' (rounded to '+em(Math.round(raw))+'; carrier fees not stated).'};
}

function pBest(P, texts){
  if(texts<=0)return {plan:'Starter', total:0, msg:0, carrier:0, base:0, note:'No SMS selected.'};
  var names=['Starter','Growth','Professional'];
  var out=[];
  for(var i=0;i<names.length;i++){
    var nm=names[i];
    var p=P.plans[nm];
    var base=p[0], rate=p[1], floor=p[2];
    var msg=texts*rate, carrier=texts*P.carrier_sms;
    var total=Math.max(floor, base+msg+carrier);
    out.push({plan:nm, base:base, rate:rate, floor:floor, msg:msg, carrier:carrier, total:Math.round(total*100)/100});
  }
  out.sort(function(a,b){return a.total-b.total;});
  var b=out[0];
  var note=b.plan+': '+em(b.base)+' base + '+n(texts)+' × $'+b.rate+' ('+em(b.msg)+') + '+n(texts)+' × $'+P.carrier_sms+' avg US carrier ('+em(b.carrier)+')'+(b.floor>0&&b.total===b.floor?' → '+em(b.floor)+' minimum':'')+'.';
  return {plan:b.plan, total:b.total, note:note, all:out};
}

function ewBest(E, profiles){
  var size=E.sizes[String(profiles)], opts=[];
  E.plans.forEach(function(p){
    var extra=Math.max(0,size.emails-p.emails);
    if(extra&&p.overage_per_1000===null)return;
    if(p.monthly===0&&profiles>p.website_contacts)return;
    var ec=Math.round(extra*(p.overage_per_1000||0)/1000*100)/100;
    var label=p.name===p.website_name?p.name:p.name+' ('+p.website_name+')';
    var math=[label+': '+em(p.monthly)+'/mo includes '+n(p.emails)+' emails'];
    if(extra)math.push(n(size.emails)+' emails - '+n(p.emails)+' included = '+n(extra)+' extra emails × $'+p.overage_per_1000+' per 1,000 = '+em(ec));
    var total=Math.round((p.monthly+ec)*100)/100;
    math.push('Total '+em(total)+'/mo for email only.');
    opts.push({total:total,plan:label,math:math,p:p,size:size});
  });
  opts.sort(function(a,b){return a.total-b.total;});
  var b=opts[0];
  b.math.push('Assumes '+n(size.emails)+' emails a month (our assumption: 10 emails per contact). SMS is not included.');
  if(profiles>b.p.website_contacts)b.math.push('Emailwish\'s own pricing page lists a limit of '+n(b.p.website_contacts)+' contacts for this plan. What happens above it is unconfirmed. Enterprise, which covers this list, would cost more; see the Emailwish pricing page.');
  b.math.push('Listing requested by Emailwish\'s team. Emailwish is not an affiliate.');
  return b;
}

function render(){
  var D=window.SP_EMAILSMS; if(!D)return;
  var profiles=parseInt($('kc-profiles').value,10);
  var kPlan=$('kc-plan').value;
  var texts=Math.max(0,Math.min(90000,parseInt($('kc-sms').value,10)||0));
  var sender=$('kc-sender').value;
  var ratio=sender==='shortcode'?D.klaviyo.us_shortcode_ratio:D.klaviyo.us_tollfree_ratio;

  var kEmail=kPlan==='marketing'?D.klaviyo.marketing_plan[String(profiles)]:D.klaviyo.email_plan[String(profiles)];
  var ks=kSms(D.klaviyo, texts, ratio);
  var kTotal=ks.cost===null?null:(kEmail+ks.cost);

  var ot=oTier(D.omnisend, profiles);
  var oEmail=texts>0?ot[2]:ot[1];
  var oPlanName=texts>0?'Pro (required for SMS)':'Standard (email only)';
  var os=oSms(D.omnisend, texts);
  var oTotal=oEmail+os.cost;

  var pb=pBest(D.postscript, texts);

  var diffHtml='';
  if(kTotal!==null){
    var diff=kTotal-oTotal;
    if(diff>0)diffHtml='Omnisend is '+em(diff)+'/mo lower ('+em(oTotal)+'/mo vs '+em(kTotal)+'/mo).';
    else if(diff<0)diffHtml='Klaviyo is '+em(-diff)+'/mo lower ('+em(kTotal)+'/mo vs '+em(oTotal)+'/mo).';
    else diffHtml='Klaviyo and Omnisend tie at '+em(kTotal)+'/mo.';
  }else{
    diffHtml='SMS credits exceed the highest verified Klaviyo spend tier we track. Omnisend comes out to '+em(oTotal)+'/mo.';
  }

  $('kc-head').innerHTML=
    '<p class=eyebrow style="margin:0 0 8px">Estimated Klaviyo bill · '+n(profiles)+' active profiles'+(texts>0?' · '+n(texts)+' US SMS/mo':' · email only')+'</p>'+
    '<p class=big>Klaviyo '+(kPlan==='marketing'?'Marketing':'Email')+' <span>'+(kTotal===null?'Check Klaviyo calculator':em(kTotal)+'/mo')+'</span></p>'+
    '<p class=muted style="margin:0">'+esc(diffHtml)+(texts>0?' Postscript (SMS only, no email): '+em(pb.total)+'/mo on '+esc(pb.plan)+'.':'')+'</p>';

  var rows=[
    {
      name:'Klaviyo ('+(kPlan==='marketing'?'Marketing':'Email')+(texts>0?' + US SMS':'')+')',
      plan:n(profiles)+' active profiles',
      total:kTotal===null?"<span class='tag np'>Check calculator</span>":em(kTotal),
      math:[
        (kPlan==='marketing'?'Marketing':'Email')+' plan at '+n(profiles)+' active profiles: '+em(kEmail)+'/mo',
        ks.note,
        'AI add-ons (beyond $10/mo Composer & 10 Customer Agent resolutions) not included.'
      ],
      url:'https://www.klaviyo.com/pricing',
      checked:D.klaviyo.checked,
      detail:'/klaviyo-pricing'
    },
    {
      name:'Omnisend ('+oPlanName+(texts>0?' + US SMS':'')+')',
      plan:n(profiles)+' contacts',
      total:em(oTotal),
      math:[
        oPlanName+' at '+n(profiles)+' contacts: '+em(oEmail)+'/mo',
        os.note,
        'List price (excludes 30% first-3-months intro promo).'
      ],
      url:'https://www.omnisend.com/pricing/',
      checked:D.omnisend.checked,
      detail:'/omnisend-pricing'
    },
    {
      name:'Postscript (SMS only)',
      plan:texts>0?pb.plan+' (no email)':'No SMS selected',
      total:em(pb.total),
      math:[
        pb.note,
        'Postscript does not publish email pricing, so this is SMS only (not like-for-like with Klaviyo + email).',
        'Optional AI Plan is +$699/mo extra.'
      ],
      url:'https://postscript.io/pricing',
      checked:D.postscript.checked,
      detail:'/postscript-pricing'
    }
  ];

  var ew=ewBest(D.emailwish,profiles);
  var ewStrict=D.emailwish.plans.filter(function(p){return profiles<=p.website_contacts;}).map(function(p){
    return p.monthly+Math.max(0,ew.size.emails-p.emails)*(p.overage_per_1000||0)/1000;
  }).sort(function(a,b){return a-b;})[0];
  ew.math=ew.math.map(function(l){return l.replace('Enterprise, which covers this list, would cost more; see the Emailwish pricing page.', 'The cheapest plan within those contact limits is '+em(ewStrict)+'/mo.');});
  rows.push({
    name:'Emailwish (email only)',
    plan:ew.plan,
    total:em(ew.total),
    math:ew.math,
    url:'https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews',
    checked:D.emailwish.checked,
    detail:'/emailwish-pricing'
  });

  window.__spKlaviyoReceiptSpec = function () {
    var senderLabel = sender === 'shortcode' ? 'Short Code' : 'Toll-Free';
    var inputsLine = n(profiles) + ' active profiles · ' + n(texts) + ' US SMS/mo · ' + senderLabel;
    var kTotalStr = kTotal === null ? 'Not public' : (em(kTotal) + '/mo');
    var kSmsStr = ks.cost === null ? 'Exceeds public tier' : ('+' + em(ks.cost) + '/mo');
    var diff = kTotal === null ? null : (kTotal - oTotal);
    var savingsBadge = diff === null ? ('Omnisend is ' + em(oTotal) + '/mo') : (diff > 0 ? ('Omnisend saves ' + em(diff) + '/mo') : (diff < 0 ? ('Klaviyo is ' + em(-diff) + '/mo lower') : 'Klaviyo and Omnisend tie'));
    var shareText = 'Klaviyo (' + (kPlan === 'marketing' ? 'Marketing' : 'Email') + '): ' + em(kEmail) + '/mo email' + (ks.cost !== null ? (' + ' + em(ks.cost) + '/mo US SMS -> ' + em(kTotal) + '/mo real bill') : ' (SMS above public tier)') + ' at ' + inputsLine + '. Omnisend (' + oPlanName + '): ' + em(oTotal) + '/mo. Calculated on https://stillprice.com/klaviyo-cost-calculator';
    return {
      calculator: 'klaviyo-cost-calculator',
      trackApp: 'klaviyo',
      filename: 'stillprice-klaviyo-receipt-' + profiles + 'profiles-' + texts + 'sms',
      title: 'Klaviyo Real Bill Receipt (Email + US SMS)',
      inputsLine: inputsLine,
      primaryLabel: 'Klaviyo · ' + (kPlan === 'marketing' ? 'Marketing plan' : 'Email plan'),
      primaryApp: 'Klaviyo',
      baseLabel: 'Email plan (' + n(profiles) + ' profiles)',
      baseAmount: em(kEmail) + '/mo',
      overageLabel: 'US SMS spend (' + n(texts) + ' texts)',
      overageAmount: kSmsStr,
      realTotal: kTotalStr,
      primaryNote: 'Checked ' + D.klaviyo.checked + ' · regular list prices (USD)',
      compareLabel: 'Like-for-like alternative',
      compareApp: 'Omnisend (' + (texts > 0 ? 'Pro + US SMS' : 'Standard') + ')',
      compareTotal: em(oTotal) + '/mo',
      comparePlan: oPlanName + ' at ' + n(profiles) + ' contacts',
      savingsBadge: savingsBadge,
      secondaryLine: texts > 0 ? ('Postscript SMS only (' + pb.plan + '): ' + em(pb.total) + '/mo incl. avg US carrier fees (no email).') : 'Add US SMS volume to compare Postscript (SMS only).',
      verifiedLine: 'Verified vendor prices (USD, monthly list prices) · checked ' + D.klaviyo.checked,
      urlStamp: 'stillprice.com/klaviyo-cost-calculator',
      shareText: shareText
    };
  };

  $('kc-rows').innerHTML=rows.map(function(r,idx){
    return '<details class=crow'+(idx===0?' open':'')+'><summary><span class=cn>'+esc(r.name)+'</span><span class=cp>'+esc(r.plan)+'</span><b class=ct>'+r.total+'</b></summary><ul>'+r.math.map(function(l){return '<li>'+esc(l)+'</li>';}).join('')+'</ul><p class=muted style="margin:6px 0 0;font-size:14px"><a href="'+esc(r.detail)+'">Full breakdown</a> · <a href="'+esc(r.url)+'" rel="nofollow noopener" target="_blank">Official pricing</a> · checked '+esc(r.checked)+'</p></details>';
  }).join('');
}

document.addEventListener('DOMContentLoaded',function(){
  ['kc-profiles','kc-plan','kc-sender'].forEach(function(id){$(id).addEventListener('change',render);});
  $('kc-slide').addEventListener('input',function(){$('kc-sms').value=this.value;render();});
  $('kc-sms').addEventListener('input',function(){$('kc-slide').value=this.value;render();});
  var dl=$('kc-rc-download'),cp=$('kc-rc-copy'),msg=$('kc-rc-msg');
  if(dl)dl.addEventListener('click',function(){if(window.__spKlaviyoReceiptSpec&&window.StillpriceReceipt)window.StillpriceReceipt.download(window.__spKlaviyoReceiptSpec());});
  if(cp)cp.addEventListener('click',function(){if(window.__spKlaviyoReceiptSpec&&window.StillpriceReceipt)window.StillpriceReceipt.copyText(window.__spKlaviyoReceiptSpec(),msg);});
  render();
});
})();
