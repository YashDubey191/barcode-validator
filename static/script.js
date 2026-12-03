// script.js
// 1. Sends numbers to Python (Flask) and shows the results
// 2. Scans barcodes / QR codes from the camera or an uploaded image


// ---------------------------------------------------------------
// Welcome screen: the name is saved in the browser's localStorage
// ---------------------------------------------------------------
function showName() {
    const name = localStorage.getItem("userName");
    if (name) {
        document.getElementById("hello-name").textContent = name;
        document.getElementById("welcome").classList.add("hidden");
    } else {
        document.getElementById("welcome").classList.remove("hidden");
        document.getElementById("name-input").focus();
    }
}

function saveName(event) {
    event.preventDefault();              // stop the form from reloading the page
    const name = document.getElementById("name-input").value.trim();
    if (name === "") {
        document.getElementById("name-input").focus();
        return;
    }
    localStorage.setItem("userName", name);
    showName();
}

function changeName() {
    document.getElementById("name-input").value = localStorage.getItem("userName") || "";
    localStorage.removeItem("userName");
    showName();
}

showName();   // runs when the page loads


// ---------------------------------------------------------------
// Send JSON to Python and get JSON back
// ---------------------------------------------------------------
async function sendToPython(url, data) {
    try {
        const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
        return await response.json();
    } catch (err) {
        return { error: "Python is not running. Run 'python app.py' and open http://127.0.0.1:5050" };
    }
}


// ---------------------------------------------------------------
// Part 1: check a number (Python picks the system)
// ---------------------------------------------------------------
async function checkNumber() {
    const box = document.getElementById("check-result");
    const r = await sendToPython("/api/check", {
        number: document.getElementById("number").value
    });

    if (r.error) {
        box.innerHTML = errorMessage(r.error);
        return;
    }

    const status = r.valid ? "good" : "bad";

    box.innerHTML = `
        <div class="result">
            <div class="verdict">
                <div class="verdict-icon ${status}">${r.valid ? "&#10003;" : "&#10005;"}</div>
                <div>
                    <div class="verdict-title ${status}">${r.valid ? "Valid" : "Invalid"} ${r.algorithm} number</div>
                    <div class="verdict-sub">Detected as ${r.algorithm}: ${r.detect_reason}</div>
                </div>
            </div>

            ${showDigits(r.number, [], true)}

            <div class="compare">
                <div class="stat">Last digit<b>${r.given}</b></div>
                <div class="stat">Calculated check digit<b>${r.expected}</b></div>
            </div>

            <details>
                <summary>How the check digit is calculated</summary>
                <p>${r.working.method}</p>
                ${workingTable(r.working)}
                <div class="formula">${r.working.formula}</div>
            </details>
        </div>`;
}

// The working as a small table: one column per digit
function workingTable(working) {
    const keys = ["digit", "op", "value"];
    let html = '<div class="working"><table>';
    for (let k = 0; k < 3; k++) {
        html += `<tr><th>${working.labels[k]}</th>`;
        for (const row of working.rows) {
            html += `<td>${row[keys[k]]}</td>`;
        }
        html += "</tr>";
    }
    return html + "</table></div>";
}


// ---------------------------------------------------------------
// Part 2: valid number vs the same number with a mistake
// ---------------------------------------------------------------
async function compareNumbers() {
    const box = document.getElementById("compare-result");
    const data = await sendToPython("/api/experiment", {
        original: document.getElementById("original").value,
        modified: document.getElementById("modified").value
    });

    if (data.error) {
        box.innerHTML = errorMessage(data.error);
        return;
    }
    if (data.changes.length === 0) {
        box.innerHTML = errorMessage("Both numbers are the same. Change at least one digit.");
        return;
    }

    const positions = data.changes.map(c => c.position);
    const changeList = data.changes.map(c => `position ${c.position}: ${c.from} &rarr; ${c.to}`).join(", ");

    let tiles = "";
    let caught = 0;
    let used = 0;
    data.results.forEach((r, i) => {
        const delay = `style="animation-delay: ${i * 90}ms"`;
        if (!r.used) {
            tiles += `<div class="system off" ${delay}>
                        <div class="system-top">${r.algorithm}</div>
                        <p>Not used: ${r.reason}</p>
                      </div>`;
            return;
        }
        used++;
        if (r.detected) caught++;
        const status = r.detected ? "good" : "bad";
        tiles += `<div class="system ${status}" ${delay}>
                    <div class="system-top">${r.algorithm}
                        <span class="tag ${status}">${r.detected ? "Caught" : "Missed"}</span>
                    </div>
                    <p>${r.reason}</p>
                  </div>`;
    });

    const allCaught = caught === used;
    const title = allCaught ? "Mistake caught"
                : caught === 0 ? "Mistake slipped through"
                : `Caught by ${caught} of ${used} systems`;
    const sub = allCaught ? "The check digit revealed the typing mistake."
                          : "The changed number still looks valid to some systems.";

    box.innerHTML = `
        <div class="result">
            <div class="verdict">
                <div class="verdict-icon ${allCaught ? "good" : "bad"}">${allCaught ? "&#10003;" : "!"}</div>
                <div>
                    <div class="verdict-title ${allCaught ? "good" : "bad"}">${title}</div>
                    <div class="verdict-sub">${sub}</div>
                </div>
            </div>

            <div class="label">Valid number</div>
            ${showDigits(data.original, positions, false)}
            <div class="label">With the mistake</div>
            ${showDigits(data.modified, positions, false)}
            <p class="mistake"><b>${data.error_type}</b> <span>(${changeList})</span></p>

            <div class="systems">${tiles}</div>
        </div>`;
}

function copyOriginal() {
    document.getElementById("modified").value = document.getElementById("original").value;
    document.getElementById("modified").focus();
}


// ---------------------------------------------------------------
// "Try" example links
// ---------------------------------------------------------------
function tryNumber(number) {
    document.getElementById("number").value = number;
    checkNumber();
}

function tryPair(original, modified) {
    document.getElementById("original").value = original;
    document.getElementById("modified").value = modified;
    compareNumbers();
}


// ---------------------------------------------------------------
// Display helpers
// ---------------------------------------------------------------

// One tile per digit. Changed digits are red, the check digit is yellow.
function showDigits(number, changedPositions, markCheckDigit) {
    let html = '<div class="digits">';
    for (let i = 0; i < number.length; i++) {
        let cls = "";
        if (changedPositions.includes(i + 1)) cls = "changed";
        else if (markCheckDigit && i === number.length - 1) cls = "check";
        html += `<span class="${cls}" style="animation-delay: ${i * 30}ms">${number[i]}</span>`;
    }
    return html + "</div>";
}

function errorMessage(text) {
    const div = document.createElement("div");
    div.textContent = text;     // keeps the message safe to display
    return `<div class="result"><div class="error-box">${div.innerHTML}</div></div>`;
}


// ---------------------------------------------------------------
// Scanner (html5-qrcode library): camera OR uploaded image
// ---------------------------------------------------------------
let scanner = null;      // the html5-qrcode object
let scanTarget = null;   // id of the input box that receives the result

function openScanner(inputId) {
    if (typeof Html5Qrcode === "undefined") {
        alert("Scanner could not load (no internet?). Please type the number instead.");
        return;
    }
    scanTarget = inputId;
    scanner = new Html5Qrcode("reader", {
        formatsToSupport: [
            Html5QrcodeSupportedFormats.QR_CODE,
            Html5QrcodeSupportedFormats.EAN_13,
            Html5QrcodeSupportedFormats.UPC_A
        ],
        verbose: false
    });
    setScanMessage("Choose camera or upload a photo of the code.");
    document.getElementById("scanner").classList.remove("hidden");
}

// Option 1: live camera
async function useCamera() {
    if (scanner.isScanning) return;
    setScanMessage("Starting camera...");
    try {
        await scanner.start(
            { facingMode: "environment" },             // back camera on phones
            { fps: 10, qrbox: { width: 250, height: 140 } },
            onScanSuccess,
            () => {}                                    // called when no code is in view - ignore
        );
        setScanMessage("Hold the code inside the box.");
    } catch (err) {
        setScanMessage("Camera not available. Use Upload image instead.");
    }
}

// Option 2: image file from the computer / phone gallery
async function scanImage(fileInput) {
    const file = fileInput.files[0];
    fileInput.value = "";                // allows choosing the same file again
    if (!file) return;

    await stopCamera();
    setScanMessage("Reading image...");
    try {
        const text = await scanner.scanFile(file, false);
        onScanSuccess(text);
    } catch (err) {
        setScanMessage("No barcode or QR code found in this image. Try a clearer photo.");
    }
}

async function onScanSuccess(text) {
    document.getElementById(scanTarget).value = text.trim();
    const target = scanTarget;
    await closeScanner();

    // In part 1, check the scanned number straight away
    if (target === "number") checkNumber();
}

async function stopCamera() {
    if (scanner && scanner.isScanning) {
        await scanner.stop();
    }
}

async function closeScanner() {
    await stopCamera();
    if (scanner) {
        try { scanner.clear(); } catch (err) { /* nothing to clear */ }
        scanner = null;
    }
    document.getElementById("scanner").classList.add("hidden");
}

function setScanMessage(text) {
    document.getElementById("scan-message").textContent = text;
}
