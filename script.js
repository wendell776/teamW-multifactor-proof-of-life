// Make sure DOM is loaded
document.addEventListener("DOMContentLoaded", () => {

    const video = document.getElementById('webcam');
    const status = document.getElementById('status');
    const verifyBtn = document.getElementById('verifyBtn');

    // If not on live.html, stop execution
    if (!video || !status || !verifyBtn) return;

    // ---------------- Webcam ----------------
    navigator.mediaDevices.getUserMedia({ video: true, audio: false })
        .then(stream => { video.srcObject = stream; })
        .catch(() => { status.textContent = "❌ Unable to access webcam"; });

    // ---------------- Prompts ----------------
    const prompts = [
        "✋ Raise your right hand",
        "↩️ Turn your head left",
        "↪️ Turn your head right",
        "😄 Smile for verification",
        "👀 Blink twice"
    ];

    let currentPrompt = 0;
    let timer = null;
    let timeLimit = 8000; // 8 seconds
    let verificationActive = false;

    // ---------------- Action Detection ----------------
    // DEMO MODE: Press SPACEBAR to simulate correct action
    function waitForAction() {
        return new Promise((resolve, reject) => {

            function keyListener(e) {
                if (e.code === "Space") {
                    document.removeEventListener("keydown", keyListener);
                    resolve();
                }
            }

            document.addEventListener("keydown", keyListener);

            timer = setTimeout(() => {
                document.removeEventListener("keydown", keyListener);
                reject();
            }, timeLimit);
        });
    }

    // ---------------- Verification Flow ----------------
    async function runVerification() {
        verificationActive = true;

        for (currentPrompt = 0; currentPrompt < prompts.length; currentPrompt++) {

            status.textContent = "📝 " + prompts[currentPrompt] + " (Press SPACE to simulate)";

            try {
                await waitForAction();
                clearTimeout(timer);
            } catch {
                status.textContent = "🚫 Time expired. Verification failed.";
                verificationActive = false;
                return;
            }
        }

        status.textContent = "✅ Human verified!";
        verificationActive = false;
    }

    // ---------------- Button ----------------
    verifyBtn.addEventListener('click', () => {
        if (!verificationActive) {
            runVerification();
        }
    });

});