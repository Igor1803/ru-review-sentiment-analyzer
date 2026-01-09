// Глобальные переменные
let currentUploadId = null;
let currentPage = 1;
let currentSentiment = '';
let sentimentChart = null;

// Инициализация
document.addEventListener('DOMContentLoaded', function() {
    initUploadArea();
    initEventListeners();
});

// Инициализация области загрузки
function initUploadArea() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            fileInput.files = files;
            handleFileSelect();
        }
    });
    
    fileInput.addEventListener('change', handleFileSelect);
}

// Обработка выбора файла
function handleFileSelect() {
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const uploadStatus = document.getElementById('uploadStatus');
    
    if (fileInput.files.length > 0) {
        const file = fileInput.files[0];
        const fileName = file.name;
        const fileSize = (file.size / 1024 / 1024).toFixed(2);
        
        uploadStatus.innerHTML = `
            <div class="alert alert-info">
                <i class="bi bi-file-earmark"></i> Выбран файл: <strong>${fileName}</strong> (${fileSize} МБ)
            </div>
        `;
        uploadBtn.disabled = false;
    } else {
        uploadStatus.innerHTML = '';
        uploadBtn.disabled = true;
    }
}

// Инициализация обработчиков событий
function initEventListeners() {
    document.getElementById('uploadBtn').addEventListener('click', uploadFile);
    document.getElementById('sentimentFilter').addEventListener('change', handleFilterChange);
    document.getElementById('exportBtn').addEventListener('click', exportData);
}

// Загрузка файла
async function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const uploadBtnText = document.getElementById('uploadBtnText');
    const uploadStatus = document.getElementById('uploadStatus');
    const spinner = uploadBtn.querySelector('.spinner-border');
    
    if (!fileInput.files.length) {
        showAlert(uploadStatus, 'Выберите файл для загрузки', 'warning');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    
    // Показываем индикатор загрузки
    uploadBtn.disabled = true;
    spinner.classList.add('active');
    uploadBtnText.textContent = 'Обработка...';
    uploadStatus.innerHTML = '<div class="alert alert-info">Загрузка и обработка файла...</div>';
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUploadId = data.upload_id;
            showAlert(uploadStatus, 
                `Файл успешно обработан! Обработано отзывов: ${data.reviews_count}, время: ${data.processing_time} сек`, 
                'success'
            );
            
            // Показываем секцию результатов
            document.getElementById('resultsSection').style.display = 'block';
            document.getElementById('uploadSection').scrollIntoView({ behavior: 'smooth' });
            
            // Загружаем статистику и отзывы
            await loadStats();
            await loadReviews();
        } else {
            showAlert(uploadStatus, data.error || 'Ошибка при загрузке файла', 'danger');
        }
    } catch (error) {
        showAlert(uploadStatus, 'Ошибка соединения с сервером', 'danger');
        console.error('Upload error:', error);
    } finally {
        uploadBtn.disabled = false;
        spinner.classList.remove('active');
        uploadBtnText.textContent = 'Загрузить и проанализировать';
    }
}

// Загрузка статистики
async function loadStats() {
    try {
        const url = `/api/stats${currentUploadId ? `?upload_id=${currentUploadId}` : ''}`;
        const response = await fetch(url);
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('statPositive').textContent = data.positive;
            document.getElementById('statNeutral').textContent = data.neutral;
            document.getElementById('statNegative').textContent = data.negative;
            document.getElementById('statTotal').textContent = data.total;
            
            // Обновляем диаграмму
            updateChart(data);
        }
    } catch (error) {
        console.error('Stats loading error:', error);
    }
}

// Загрузка отзывов
async function loadReviews(page = 1) {
    const tableBody = document.getElementById('reviewsTableBody');
    tableBody.innerHTML = '<tr><td colspan="4" class="text-center">Загрузка...</td></tr>';
    
    try {
        const params = new URLSearchParams({
            page: page,
            per_page: 20
        });
        
        if (currentUploadId) {
            params.append('upload_id', currentUploadId);
        }
        
        if (currentSentiment) {
            params.append('sentiment', currentSentiment);
        }
        
        const response = await fetch(`/api/reviews?${params}`);
        const data = await response.json();
        
        if (response.ok) {
            currentPage = page;
            renderReviews(data.reviews);
            renderPagination(data);
        } else {
            tableBody.innerHTML = `<tr><td colspan="4" class="text-center text-danger">Ошибка загрузки данных</td></tr>`;
        }
    } catch (error) {
        console.error('Reviews loading error:', error);
        tableBody.innerHTML = `<tr><td colspan="4" class="text-center text-danger">Ошибка соединения</td></tr>`;
    }
}

// Отображение отзывов в таблице
function renderReviews(reviews) {
    const tableBody = document.getElementById('reviewsTableBody');
    
    if (reviews.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="4" class="text-center">Отзывы не найдены</td></tr>';
        return;
    }
    
    tableBody.innerHTML = reviews.map(review => {
        const sentimentClass = {
            'positive': 'success',
            'neutral': 'warning',
            'negative': 'danger'
        }[review.sentiment] || 'secondary';
        
        const sentimentText = {
            'positive': 'Положительный',
            'neutral': 'Нейтральный',
            'negative': 'Отрицательный'
        }[review.sentiment] || review.sentiment;
        
        const score = review.sentiment_score !== null ? 
            `<span class="badge bg-light text-dark">${(review.sentiment_score * 100).toFixed(1)}%</span>` : 
            '<span class="text-muted">-</span>';
        
        return `
            <tr>
                <td>${review.id}</td>
                <td>${escapeHtml(review.text)}</td>
                <td><span class="badge bg-${sentimentClass} sentiment-badge">${sentimentText}</span></td>
                <td>${score}</td>
            </tr>
        `;
    }).join('');
}

// Отображение пагинации
function renderPagination(data) {
    const pagination = document.getElementById('pagination');
    
    if (data.pages <= 1) {
        pagination.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // Предыдущая страница
    html += `
        <li class="page-item ${data.page === 1 ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadReviews(${data.page - 1}); return false;">Предыдущая</a>
        </li>
    `;
    
    // Номера страниц
    for (let i = 1; i <= data.pages; i++) {
        if (i === 1 || i === data.pages || (i >= data.page - 2 && i <= data.page + 2)) {
            html += `
                <li class="page-item ${i === data.page ? 'active' : ''}">
                    <a class="page-link" href="#" onclick="loadReviews(${i}); return false;">${i}</a>
                </li>
            `;
        } else if (i === data.page - 3 || i === data.page + 3) {
            html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
        }
    }
    
    // Следующая страница
    html += `
        <li class="page-item ${data.page === data.pages ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadReviews(${data.page + 1}); return false;">Следующая</a>
        </li>
    `;
    
    pagination.innerHTML = html;
}

// Обработка изменения фильтра
function handleFilterChange() {
    currentSentiment = document.getElementById('sentimentFilter').value;
    currentPage = 1;
    loadReviews(1);
    loadStats(); // Обновляем статистику с учетом фильтра
}

// Обновление диаграммы
function updateChart(stats) {
    const ctx = document.getElementById('sentimentChart').getContext('2d');
    
    if (sentimentChart) {
        sentimentChart.destroy();
    }
    
    sentimentChart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: ['Положительные', 'Нейтральные', 'Отрицательные'],
            datasets: [{
                data: [stats.positive, stats.neutral, stats.negative],
                backgroundColor: [
                    '#198754',
                    '#ffc107',
                    '#dc3545'
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0;
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

// Экспорт данных
function exportData() {
    const params = new URLSearchParams();
    
    if (currentUploadId) {
        params.append('upload_id', currentUploadId);
    }
    
    if (currentSentiment) {
        params.append('sentiment', currentSentiment);
    }
    
    window.location.href = `/api/export?${params}`;
}

// Вспомогательные функции
function showAlert(container, message, type) {
    container.innerHTML = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
