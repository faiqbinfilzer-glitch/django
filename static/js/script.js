document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) {
        event.preventDefault();
      }
    });
  });

  document.querySelectorAll("input:not([type=radio]):not([type=hidden]):not([type=submit]), select, textarea").forEach(function (field) {
    field.classList.add(field.tagName === "SELECT" ? "form-select" : "form-control");
  });
});
