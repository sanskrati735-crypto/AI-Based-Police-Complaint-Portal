
function showTab(tabName, button) {

    document.querySelectorAll(".tab-content").forEach(function(tab) {
        tab.classList.remove("active");
    });

    document.querySelectorAll(".tab-button").forEach(function(btn) {
        btn.classList.remove("active");
    });

    document.getElementById(tabName).classList.add("active");

    button.classList.add("active");
}


// SHOW / HIDE PASSWORD

function togglePassword(inputId, icon) {

    const passwordInput = document.getElementById(inputId);

    if (passwordInput.type === "password") {

        passwordInput.type = "text";
        icon.textContent = "🙈";

    } else {

        passwordInput.type = "password";
        icon.textContent = "👁";

    }
}
