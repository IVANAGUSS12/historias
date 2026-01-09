(function(){
  function qs(sel, ctx){ return (ctx||document).querySelector(sel); }
  function qsa(sel, ctx){ return Array.from((ctx||document).querySelectorAll(sel)); }

  // Auto-submit filters when user presses Enter in any filter input with data-autosubmit="1"
  qsa('[data-autosubmit="1"]').forEach(function(el){
    el.addEventListener('keydown', function(ev){
      if(ev.key === 'Enter'){
        var form = el.closest('form');
        if(form){ form.submit(); }
      }
    });
  });

  // Documento list: click selects and loads into iframe
  qsa('[data-doc-link]').forEach(function(a){
    a.addEventListener('click', function(ev){
      ev.preventDefault();
      var url = a.getAttribute('href');
      var iframe = qs('#pdfFrame');
      if(iframe){ iframe.setAttribute('src', url); }
      qsa('.doc-item').forEach(function(it){ it.classList.remove('active'); });
      var wrap = a.closest('.doc-item');
      if(wrap){ wrap.classList.add('active'); }
    });
  });

  // Optional: if iframe has no src, try first doc link
  window.addEventListener('load', function(){
    var iframe = qs('#pdfFrame');
    if(iframe && !iframe.getAttribute('src')){
      var first = qs('[data-doc-link]');
      if(first){ first.click(); }
    }
  });
})();
