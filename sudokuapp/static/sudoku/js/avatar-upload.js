// Avatar Upload Drag & Drop Functionality
document.addEventListener('DOMContentLoaded', function() {
    const uploadInput = document.querySelector('.custom-avatar-input');
    const uploadSection = document.querySelector('.custom-avatar-section');
    
    if (!uploadInput || !uploadSection) return;

    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadSection.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // Highlight drop area when item is dragged over it
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadSection.addEventListener(eventName, () => {
            uploadSection.classList.add('drag-over');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        uploadSection.addEventListener(eventName, () => {
            uploadSection.classList.remove('drag-over');
        }, false);
    });

    // Handle dropped files
    uploadSection.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            uploadInput.files = files;
            // Optional: Show file name or preview
            showFilePreview(files[0]);
        }
    }, false);

    // Handle file input change
    uploadInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            showFilePreview(e.target.files[0]);
        }
    });

    function showFilePreview(file) {
         if (file) {
            if (!file.type.startsWith('image/')) {
                window.showCustomAlert('Please select an image file');
                uploadInput.value = '';
                return;
            }
        }

        // Validate file size (5MB max)
        const maxSize = 5 * 1024 * 1024;
        if (file.size > maxSize) {
            window.showCustomAlert('File size must be less than 5MB');
            uploadInput.value = '';
            return;
        }

        // Show preview
        const reader = new FileReader();
        reader.onload = (e) => {
            let preview = document.querySelector('.file-preview');
            if (!preview) {
                preview = document.createElement('div');
                preview.className = 'file-preview';
                uploadSection.insertBefore(preview, uploadSection.querySelector('.custom-avatar-upload-label'));
            }
            preview.innerHTML = `
                <div class="preview-info">
                    <img src="${e.target.result}" alt="Preview" class="preview-image">
                    <p class="preview-name">${file.name}</p>
                </div>
            `;
        };
        reader.readAsDataURL(file);
    }
});
