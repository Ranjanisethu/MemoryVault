const hamburger = document.getElementById("hamburger");
const sidebar = document.getElementById("sidebar");
const mainContent = document.getElementById("main-content");

hamburger.addEventListener("click", () => {
  sidebar.classList.toggle("closed");
  mainContent.classList.toggle("full-width");
});
