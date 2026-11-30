(function () {
  const select = document.getElementById('home-category');
  const cards = Array.from(document.querySelectorAll('.home-articles > .card'));
  const empty = document.getElementById('home-no-results');
  if (!select || !cards.length) return;
  function update() {
    const value = select.value.trim().toLocaleLowerCase('fr');
    let shown = 0;
    cards.forEach((card) => {
      const match = !value || (card.dataset.category || '').trim().toLocaleLowerCase('fr') === value;
      // L'accueil garde 25 articles au maximum en mode « Toutes les catégories ».
      card.hidden = !match || (!value && shown >= 25);
      if (match) shown++;
    });
    if (empty) empty.hidden = shown > 0;
  }
  select.addEventListener('change', update);
  update();
})();
