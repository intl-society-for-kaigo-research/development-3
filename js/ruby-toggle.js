document.addEventListener("DOMContentLoaded", () => {

  const toolbar = document.querySelector(
    "#quarto-header .quarto-navbar-tools"
  );

  if (!toolbar) {
    console.warn("Quarto navbar tools not found");
    return;
  }

  const button = document.createElement("button");

  button.id = "ruby-toggle";
  button.type = "button";
  button.className = "btn btn-sm";
  button.textContent = "よみ OFF";
  button.title = "よみの表示・非表示";

  button.addEventListener("click", () => {
    document.body.classList.toggle("ruby-off");

    button.textContent =
      document.body.classList.contains("ruby-off")
        ? "よみ ON"
        : "よみ OFF";
  });

  toolbar.appendChild(button);
});