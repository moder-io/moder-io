"use strict";

const theme = document.querySelector("#theme");
const preference = matchMedia("(prefers-color-scheme: light)");
const root = document.documentElement;
const themeKey = "moder-io-portfolio-theme";

function updateTheme() {
  const light = (root.dataset.theme || (preference.matches ? "light" : "dark")) === "light";
  theme.setAttribute("aria-pressed", String(light));
}

try {
  const stored = localStorage.getItem(themeKey);
  if (stored === "dark" || stored === "light") root.dataset.theme = stored;
} catch {
  // The operating system preference still works when storage is disabled.
}

theme.hidden = false;
updateTheme();
theme.addEventListener("click", () => {
  root.dataset.theme = theme.getAttribute("aria-pressed") === "true" ? "dark" : "light";
  updateTheme();
  try {
    localStorage.setItem(themeKey, root.dataset.theme);
  } catch {
    // The chosen theme still applies for the current page.
  }
});
preference.addEventListener("change", updateTheme);

const filters = document.querySelector("#filters");

if (filters) {
  const search = document.querySelector("#search");
  const category = document.querySelector("#category");
  const technology = document.querySelector("#technology");
  const results = document.querySelector("#results");
  const empty = document.querySelector("#no-results");
  const cards = [...document.querySelectorAll(".project")];
  const normalize = (text) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

  function filterProjects() {
    const terms = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const card of cards) {
      const match = (!category.value || card.dataset.category === category.value)
        && (!technology.value || card.dataset.stack.split("|").includes(technology.value))
        && terms.every((term) => normalize(card.dataset.search).includes(term));
      card.hidden = !match;
      count += Number(match);
    }
    empty.hidden = count > 0;
    results.textContent = count === 1 ? "1 proyecto" : `${count} proyectos`;
  }

  filters.hidden = false;
  filters.addEventListener("input", filterProjects);
}
