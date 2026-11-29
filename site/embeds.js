(function(){
  var KEY='haiko-consent';
  function granted(){ try{ return localStorage.getItem(KEY)==='all'; }catch(e){ return false; } }
  window.HAIKO_CONSENT={ granted:granted, set:function(v){ try{localStorage.setItem(KEY,v);}catch(e){} window.dispatchEvent(new CustomEvent('haiko-consent',{detail:v})); }, reset:function(){ try{localStorage.removeItem(KEY);}catch(e){} window.dispatchEvent(new CustomEvent('haiko-consent-reset')); } };
  function placeholder(host, label){
    host.innerHTML='';
    var b=document.createElement('div');
    b.style.cssText='display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;min-height:inherit;height:100%;padding:28px;border-radius:28px;background:#eceeff;text-align:center;font-family:Poppins,sans-serif;';
    var p=document.createElement('p'); p.textContent=label; p.style.cssText='margin:0;font-size:14px;color:#000;max-width:360px;line-height:1.5;';
    var btn=document.createElement('button'); btn.type='button'; btn.textContent='Afficher le contenu';
    btn.style.cssText='padding:12px 22px;border-radius:999px;border:0;background:#000aff;color:#fffcf1;font-family:Poppins,sans-serif;font-size:11px;font-weight:600;letter-spacing:0.2em;text-transform:uppercase;cursor:pointer;';
    btn.onclick=function(){ window.HAIKO_CONSENT.set('all'); };
    b.appendChild(p); b.appendChild(btn); host.appendChild(b);
  }
  function loadPlatform(){
    if (document.querySelector('script[data-elfsight-platform]')) return;
    var s=document.createElement('script'); s.src='https://elfsightcdn.com/platform.js'; s.async=true; s.setAttribute('data-elfsight-platform','');
    document.head.appendChild(s);
  }
  function gate(el, mount, label){
    el.style.display='block';
    var run=function(){ if(el._mounted) return; if(granted()){ el._mounted=true; el.innerHTML=''; mount(); } else placeholder(el,label); };
    run(); window.addEventListener('haiko-consent', run);
  }
  if (!customElements.get('elfsight-widget')) customElements.define('elfsight-widget', class extends HTMLElement {
    connectedCallback(){
      if (this._done) return;
      var id=this.getAttribute('data-app-id')||this.getAttribute('app-id')||this.getAttribute('appid')||this.appId; if(!id) return; this._done=true;
      var self=this;
      gate(this, function(){ var d=document.createElement('div'); d.className='elfsight-app-'+id; d.setAttribute('data-elfsight-app-lazy',''); self.appendChild(d); loadPlatform(); },
        this.getAttribute('data-label')||'Ce contenu est fourni par un service tiers qui dépose des cookies.');
    }
  });
  if (!customElements.get('consent-map')) customElements.define('consent-map', class extends HTMLElement {
    connectedCallback(){
      if (this._done) return; this._done=true;
      var src=this.getAttribute('data-src'), title=this.getAttribute('data-title')||'Carte', self=this;
      gate(this, function(){ var f=document.createElement('iframe'); f.src=src; f.title=title; f.loading='lazy'; f.referrerPolicy='no-referrer-when-downgrade'; f.style.cssText='display:block;width:100%;height:100%;min-height:320px;border:0;'; self.appendChild(f); },
        'La carte Google Maps dépose des cookies.');
    }
  });
})();
