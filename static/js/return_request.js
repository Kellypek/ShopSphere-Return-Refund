
document.addEventListener("DOMContentLoaded", function () {

    const uploadArea = document.getElementById("uploadArea");
    const fileInput = document.getElementById("attachments");
    const browseButton = document.getElementById("browseFiles");
    const selectedFiles = document.getElementById("selectedFiles");
    const form = document.querySelector(".return-form");

    if (!uploadArea || !fileInput) return;

    const allowedExtensions = ["jpg", "jpeg", "png", "webp", "pdf"];
    const maxFiles = 3;
    const maxSize = 5 * 1024 * 1024;

    function getExtension(filename) {
        return filename.split(".").pop().toLowerCase();
    }

    function displayFiles() {

        selectedFiles.innerHTML = "";

        Array.from(fileInput.files).forEach((file, index) => {

            const fileCard = document.createElement("div");
            fileCard.className = "selected-file";

            const fileIcon = document.createElement("i");
            fileIcon.setAttribute(
                "data-lucide",
                file.type === "application/pdf" ? "file-text" : "image"
            );

            const fileInfo = document.createElement("div");
            fileInfo.className = "selected-file-info";

            const fileName = document.createElement("strong");
            fileName.textContent = file.name;

            const fileSize = document.createElement("small");
            fileSize.textContent =
                (file.size / (1024 * 1024)).toFixed(2) + " MB";

            const removeButton = document.createElement("button");
            removeButton.type = "button";
            removeButton.textContent = "Remove";

            removeButton.addEventListener("click", function () {

                const transfer = new DataTransfer();

                Array.from(fileInput.files).forEach((existingFile, i) => {
                    if (i !== index) {
                        transfer.items.add(existingFile);
                    }
                });

                fileInput.files = transfer.files;
                displayFiles();
            });

            fileInfo.appendChild(fileName);
            fileInfo.appendChild(fileSize);

            fileCard.appendChild(fileIcon);
            fileCard.appendChild(fileInfo);
            fileCard.appendChild(removeButton);

            selectedFiles.appendChild(fileCard);
        });

        if (window.lucide) {
            lucide.createIcons();
        }
    }

    function validateFiles(files) {

        if (files.length > maxFiles) {
            alert("You can upload a maximum of 3 files.");
            return false;
        }

        for (const file of files) {

            const extension = getExtension(file.name);

            if (!allowedExtensions.includes(extension)) {
                alert("Unsupported file type: " + file.name);
                return false;
            }

            if (file.size > maxSize) {
                alert(file.name + " exceeds the 5 MB limit.");
                return false;
            }

        }

        return true;
    }

    browseButton.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        fileInput.click();
    });

    uploadArea.addEventListener("click", function (event) {
        if (event.target.closest("button")) return;
        fileInput.click();
    });

    fileInput.addEventListener("change", function () {
        console.log("Selected files:", fileInput.files.length);
        console.log("Files:", Array.from(fileInput.files).map(file => file.name));

        if (!validateFiles(fileInput.files)) {
            fileInput.value = "";
        }

        displayFiles();
    });

    uploadArea.addEventListener("dragover", function (event) {
        event.preventDefault();
        uploadArea.classList.add("drag-over");
    });

    uploadArea.addEventListener("dragleave", function () {
        uploadArea.classList.remove("drag-over");
    });

    uploadArea.addEventListener("drop", function (event) {

        event.preventDefault();
        uploadArea.classList.remove("drag-over");

        const transfer = new DataTransfer();

        Array.from(event.dataTransfer.files).forEach(file => {
            transfer.items.add(file);
        });

        if (validateFiles(transfer.files)) {
            fileInput.files = transfer.files;
            displayFiles();
        }
    });

    form.addEventListener("reset", function () {
        setTimeout(displayFiles, 0);
    });

});

// Return & Refund Policy Dropdown
document.addEventListener("DOMContentLoaded", function () {

    const toggle = document.getElementById("refundPolicyToggle");
    const content = document.getElementById("refundPolicyContent");

    if (!toggle || !content) return;

    toggle.addEventListener("click", function () {

        const isExpanded = toggle.getAttribute("aria-expanded") === "true";

        toggle.setAttribute("aria-expanded", String(!isExpanded));
        content.hidden = isExpanded;

    });

});
