
function handleGoogleCredential(response) {
    const message = document.getElementById("googleLoginMessage");
    const container = document.getElementById("googleLoginContainer");

    message.textContent = "Signing in...";

    const loginUrl = container.dataset.loginUrl;

    fetch(loginUrl, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify({
            credential: response.credential
        })
    })
    .then(async (result) => {
        const data = await result.json();

        if (!result.ok || !data.success) {
            throw new Error(
                data.message || "Google sign-in failed."
            );
        }

        window.location.href = data.redirect;
    })
    .catch((error) => {
        console.error("Google Sign-In Error:", error);
        message.textContent = error.message;
    });
}

function initializeGoogleSignIn() {
    const container = document.getElementById("googleLoginContainer");

    if (!container) return;

    const clientId = container.dataset.clientId;
    const button = document.getElementById("googleSignInButton");
    const message = document.getElementById("googleLoginMessage");

    if (!clientId) {
        message.textContent = "Google Sign-In is not configured.";
        return;
    }

    if (!window.google || !google.accounts || !google.accounts.id) {
        message.textContent = "Google Sign-In could not be loaded.";
        return;
    }

    google.accounts.id.initialize({
        client_id: clientId,
        callback: handleGoogleCredential
    });

    google.accounts.id.renderButton(button, {
        theme: "outline",
        size: "large",
        shape: "rectangular",
        text: "continue_with",
        width: 320
    });
}

function waitForGoogleSDK() {
    if (window.google && google.accounts && google.accounts.id) {
        initializeGoogleSignIn();
        return;
    }

    setTimeout(waitForGoogleSDK, 200);
}

waitForGoogleSDK();
