// General page interactions. No financial logic lives here - that is done in Python.
document.addEventListener("DOMContentLoaded", function () {

  // Loading state: disable the submit button once a form is submitted
  document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector('button[type="submit"]');
      if (button) { button.classList.add("is-loading"); }
    });
  });

  // Confirm before dangerous actions: <form data-confirm="Are you sure?">
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });

  // Auto-hide success messages after a few seconds
  document.querySelectorAll(".alert-success").forEach(function (alertBox) {
    setTimeout(function () {
      var instance = bootstrap.Alert.getOrCreateInstance(alertBox);
      instance.close();
    }, 5000);
  });

  // Category dropdown on the transaction form only shows categories of the chosen type
  var typeSelect = document.getElementById("type");
  var categorySelect = document.getElementById("category_id");
  if (typeSelect && categorySelect) {
    var allOptions = Array.prototype.slice.call(categorySelect.options);
    var filterCategories = function () {
      var chosen = typeSelect.value;
      var current = categorySelect.value;
      categorySelect.innerHTML = "";
      allOptions.forEach(function (option) {
        if (option.getAttribute("data-type") === chosen) {
          categorySelect.appendChild(option);
        }
      });
      if (Array.prototype.some.call(categorySelect.options, function (o) { return o.value === current; })) {
        categorySelect.value = current;
      }
    };
    typeSelect.addEventListener("change", filterCategories);
    filterCategories();
  }
});
