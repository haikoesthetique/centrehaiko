(function(){
  var KEY='haiko-consent';
  function get(){try{return localStorage.getItem(KEY)}catch(e){return null}}
  function gtagConsent(v){ if(typeof gtag==='function') gtag('consent','update',{analytics_storage:v==='all'?'granted':'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}); }
  window.HAIKO_CONSENT={ set:function(v){ try{localStorage.setItem(KEY,v)}catch(e){} gtagConsent(v); window.dispatchEvent(new CustomEvent('haiko-consent',{detail:v})); hide(); } };
  var banner;
  function hide(){ if(banner) banner.classList.remove('show'); }
  function show(){ if(banner) banner.classList.add('show'); }
  document.addEventListener('DOMContentLoaded',function(){
    // Mobile menu
    var bt=document.querySelector('.hk-burger'), mm=document.querySelector('.hk-mobile');
    if(bt&&mm) bt.addEventListener('click',function(){ var o=mm.classList.toggle('open'); bt.setAttribute('aria-expanded',o?'true':'false'); });
    // Cookies
    banner=document.querySelector('.hk-cookies');
    if(banner){
      banner.querySelector('.yes').addEventListener('click',function(){ HAIKO_CONSENT.set('all'); });
      banner.querySelector('.no').addEventListener('click',function(){ HAIKO_CONSENT.set('necessary'); });
      if(!get()) show(); else gtagConsent(get());
    }
    document.querySelectorAll('[data-manage-cookies]').forEach(function(b){ b.addEventListener('click',function(){ try{localStorage.removeItem(KEY)}catch(e){} show(); }); });
    document.addEventListener('click',function(e){ var a=e.target.closest&&e.target.closest('a[href*="planity.com"]'); if(a&&typeof gtag==='function') gtag('event','clic_reservation',{link_url:a.href,page_path:location.pathname}); var t=e.target.closest&&e.target.closest('a[href^="tel:"]'); if(t&&typeof gtag==='function') gtag('event','clic_telephone'); });
    // Filters (Tarifs / Blog)
    var btns=document.querySelectorAll('button[data-filter]');
    if(btns.length){
      var items=document.querySelectorAll('[data-cat]');
      var isBlog=!!document.querySelector('article[data-cat]');
      btns.forEach(function(b){ b.addEventListener('click',function(){
        var f=b.getAttribute('data-filter');
        btns.forEach(function(x){ var on=x===b; x.style.background=on?'#000aff':'#ffffff'; x.style.color=on?'#fffcf1':'#000'; });
        items.forEach(function(it){ var c=it.getAttribute('data-cat'); var vis=isBlog?(f==='Tous les articles'||c===f):(c===f); it.style.display=vis?'flex':'none'; });
      }); });
      if(!isBlog){ var start=document.querySelector('button[data-filter="Visage"]'); if(start) start.click(); }
    }
  });
})();
