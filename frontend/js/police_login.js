function toggleMenu() {

    const navLinks = document.getElementById("navLinks");
    const menuButton = document.querySelector(".menu-toggle");

    navLinks.classList.toggle("active");

    menuButton.setAttribute(
        "aria-expanded",
        navLinks.classList.contains("active")
    );
}


function togglePassword() {

    const passwordInput = document.getElementById("password");
    const icon = document.querySelector(".toggle-password");

    if (passwordInput.type === "password") {

        passwordInput.type = "text";
        icon.textContent = "🙈";

    } else {

        passwordInput.type = "password";
        icon.textContent = "👁";

    }
}