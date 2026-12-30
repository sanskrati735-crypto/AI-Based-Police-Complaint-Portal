
function toggleMenu() {

    const navLinks = document.getElementById("navLinks");
    const menuButton = document.querySelector(".menu-toggle");

    navLinks.classList.toggle("active");

    menuButton.setAttribute(
        "aria-expanded",
        navLinks.classList.contains("active")
    );

}
