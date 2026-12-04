document.addEventListener('DOMContentLoaded', () => {

    checkAuthAndLoad();

    initDragAndDrop();

    const aiBtn = document.getElementById('ai-btn');
    if (aiBtn) {
        aiBtn.addEventListener('click', getAIAdvice);
    }
});


async function checkAuthAndLoad() {
    try {
        const response = await fetch('/api/auth/me');
        if (response.ok) {
            const user = await response.json();
            console.log(`Авторизован как: ${user.username} (${user.role})`);
            loadTasks();
        } else {
            console.warn('Пользователь не авторизован. Задачи не загружены.');

            showMessage('Вы не авторизованы. Войдите в систему, чтобы увидеть задачи.', 'error');
        }
    } catch (error) {
        console.error('Ошибка при проверке авторизации:', error);
    }
}

async function loadTasks() {
    try {
        const response = await fetch('/api/tasks');
        const tasks = await response.json();

        document.getElementById('todo-list').innerHTML = '';
        document.getElementById('in_progress-list').innerHTML = '';
        document.getElementById('done-list').innerHTML = '';

        tasks.forEach(task => {
            renderTask(task);
        });
    } catch (error) {
        console.error('Ошибка при загрузке задач:', error);
    }
}

function renderTask(task) {
    const card = document.createElement('div');
    card.className = 'task-card';
    card.id = `task-${task.id}`;
    card.draggable = true;

    card.dataset.taskId = task.id;

    let deadlineHtml = '';
    if (task.deadline) {
        const date = new Date(task.deadline).toLocaleDateString('ru-RU');
        deadlineHtml = `<span class="deadline">📅 ${date}</span>`;
    }

    card.innerHTML = `
        <h3>${task.title}</h3>
        <p>${task.description || 'Нет описания'}</p>
        ${deadlineHtml}
    `;

    const targetList = document.getElementById(`${task.status}-list`);
    if (targetList) {
        targetList.appendChild(card);
    } else {
        document.getElementById('todo-list').appendChild(card);
    }
}

function initDragAndDrop() {
    const taskLists = document.querySelectorAll('.task-list');
    const columns = document.querySelectorAll('.column');

    document.addEventListener('dragstart', (e) => {
        if (e.target.classList.contains('task-card')) {
            e.dataTransfer.setData('text/plain', e.target.dataset.taskId);
            e.target.classList.add('dragging');
            setTimeout(() => e.target.style.opacity = '0.5', 0);
        }
    });

    document.addEventListener('dragend', (e) => {
        if (e.target.classList.contains('task-card')) {
            e.target.classList.remove('dragging');
            e.target.style.opacity = '1';
        }
    });

    taskLists.forEach(list => {
        list.addEventListener('dragover', (e) => {
            e.preventDefault();
            list.classList.add('drag-over');
        });

        list.addEventListener('dragleave', () => {
            list.classList.remove('drag-over');
        });

        list.addEventListener('drop', async (e) => {
            e.preventDefault();
            list.classList.remove('drag-over');

            const taskId = e.dataTransfer.getData('text/plain');
            const taskCard = document.getElementById(`task-${taskId}`);

            if (!taskCard) return;


            const newStatus = list.parentElement.dataset.status;

            list.appendChild(taskCard);

            try {
                const response = await fetch(`/api/tasks/${taskId}/status`, {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ status: newStatus })
                });

                if (!response.ok) {
                    throw new Error('Ошибка сервера при обновлении статуса');
                }
                console.log(`Задача ${taskId} перемещена в ${newStatus}`);
            } catch (error) {
                console.error('Ошибка:', error);
                showMessage('Не удалось сохранить изменения. Попробуйте еще раз.', 'error');

            }
        });
    });
}

async function getAIAdvice() {
    const aiBtn = document.getElementById('ai-btn');
    const originalText = aiBtn.innerText;

    aiBtn.innerText = '⏳ Думаю...';
    aiBtn.disabled = true;

    try {
        const response = await fetch('/api/ai/advice');
        const data = await response.json();

        if (response.ok) {
            alert(`🤖 Совет ИИ:\n\n${data.advice}`);
        } else {
            alert(`Ошибка: ${data.message}`);
        }
    } catch (error) {
        console.error('Ошибка при запросе к ИИ:', error);
        alert('Не удалось получить совет от ИИ.');
    } finally {
        aiBtn.innerText = originalText;
        aiBtn.disabled = false;
    }
}

function showMessage(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerText = message;

    toast.style.position = 'fixed';
    toast.style.bottom = '20px';
    toast.style.right = '20px';
    toast.style.padding = '12px 24px';
    toast.style.borderRadius = '8px';
    toast.style.color = 'white';
    toast.style.fontWeight = '500';
    toast.style.zIndex = '1000';
    toast.style.backgroundColor = type === 'error' ? '#e57373' : '#9575cd';
    toast.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3000);
}