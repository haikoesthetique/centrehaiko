/* Pop-up « Diagnostic de peau offert » – Centre Haïko
   - s'affiche 3 secondes après l'arrivée sur la page
   - jamais sur la page Noël Infinity Core
   - une seule fois par visite (pas à chaque page)
   - se ferme avec la croix, en cliquant à côté ou avec la touche Échap
   - un clic sur l'image ouvre Planity */
(function(){
  var LIEN='https://www.planity.com/haiko-13006-marseille';
  var IMAGE='/images/popup-diagnostic-peau-offert.webp';
  var DELAI=3000;
  var PAGES_EXCLUES=[/^\/noel-infinity-core(\.html)?\/?$/i];
  var CLE='haiko-popup-diagnostic-vue';

  var chemin=location.pathname;
  for(var i=0;i<PAGES_EXCLUES.length;i++){ if(PAGES_EXCLUES[i].test(chemin)) return; }
  try{ if(sessionStorage.getItem(CLE)) return; }catch(e){}

  var css=''+
  '.hk-pop{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(0,0,0,.55);opacity:0;transition:opacity .3s ease}'+
  '.hk-pop.show{opacity:1}'+
  '.hk-pop-box{position:relative;width:100%;max-width:760px;transform:translateY(16px) scale(.98);transition:transform .3s ease}'+
  '.hk-pop.show .hk-pop-box{transform:none}'+
  '.hk-pop-box a{display:block;border-radius:22px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.35);line-height:0}'+
  '.hk-pop-box img{display:block;width:100%;height:auto}'+
  '.hk-pop-close{position:absolute;top:-14px;right:-14px;width:44px;height:44px;border-radius:50%;border:2px solid #000aff;background:#fffcf1;color:#000aff;font:600 26px/1 Poppins,sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(0,0,0,.25);padding:0}'+
  '.hk-pop-close:hover{background:#fffa22}'+
  '@media (max-width:600px){.hk-pop-box a{border-radius:14px}.hk-pop-close{top:-18px;right:-6px;width:40px;height:40px}}';

  function ouvrir(){
    try{ sessionStorage.setItem(CLE,'1'); }catch(e){}
    var st=document.createElement('style'); st.textContent=css; document.head.appendChild(st);
    var pop=document.createElement('div');
    pop.className='hk-pop';
    pop.setAttribute('role','dialog');
    pop.setAttribute('aria-modal','true');
    pop.setAttribute('aria-label','Diagnostic de peau offert');
    pop.innerHTML='<div class="hk-pop-box">'+
      '<button type="button" class="hk-pop-close" aria-label="Fermer">&times;</button>'+
      '<a href="'+LIEN+'" target="_blank" rel="noopener"><img src="'+IMAGE+'" width="1200" height="758" alt="Diagnostic de peau offert au Centre Haïko – 30 minutes au lieu de 49 €. Je réserve mon diagnostic offert"></a>'+
      '</div>';
    document.body.appendChild(pop);
    function fermer(){ pop.classList.remove('show'); document.removeEventListener('keydown',clavier); setTimeout(function(){ if(pop.parentNode) pop.parentNode.removeChild(pop); },300); }
    function clavier(e){ if(e.key==='Escape') fermer(); }
    pop.querySelector('.hk-pop-close').addEventListener('click',fermer);
    pop.addEventListener('click',function(e){ if(e.target===pop) fermer(); });
    pop.querySelector('a').addEventListener('click',function(){ if(typeof gtag==='function') gtag('event','clic_popup_diagnostic'); setTimeout(fermer,100); });
    document.addEventListener('keydown',clavier);
    requestAnimationFrame(function(){ requestAnimationFrame(function(){ pop.classList.add('show'); pop.querySelector('.hk-pop-close').focus({preventScroll:true}); }); });
  }

  // Précharge l'image puis affiche au bout de 3 s
  var pre=new Image(); pre.src=IMAGE;
  setTimeout(ouvrir,DELAI);
})();
