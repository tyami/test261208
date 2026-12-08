/*
 * 위 메뉴 접기(☰)와 하위 메뉴 드롭다운.
 * jQuery · bootstrap.js 없이 같은 마크업(data-toggle="collapse" · "dropdown")을 그대로 쓴다.
 * 클래스 이름은 Bootstrap 3 CSS가 이미 정의한 것(in · collapsed · open)을 쓴다.
 */
(function () {
  document.addEventListener('click', function (event) {
    var collapseToggle = event.target.closest('[data-toggle="collapse"]');
    if (collapseToggle) {
      event.preventDefault();
      var target = document.querySelector(collapseToggle.getAttribute('data-target'));
      if (target) {
        var isOpen = target.classList.toggle('in');
        collapseToggle.classList.toggle('collapsed', !isOpen);
        collapseToggle.setAttribute('aria-expanded', String(isOpen));
      }
      return;
    }

    var dropdownToggle = event.target.closest('[data-toggle="dropdown"]');
    var item = dropdownToggle && dropdownToggle.closest('li');
    document.querySelectorAll('li.open').forEach(function (el) {
      if (el !== item) {
        el.classList.remove('open');
        var toggle = el.querySelector('[data-toggle="dropdown"]');
        if (toggle) { toggle.setAttribute('aria-expanded', 'false'); }
      }
    });
    if (dropdownToggle && item) {
      event.preventDefault();
      var opened = item.classList.toggle('open');
      dropdownToggle.setAttribute('aria-expanded', String(opened));
    }
  });
})();
