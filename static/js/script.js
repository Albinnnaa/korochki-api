let currentUser = null;

async function api(url, method = 'GET', body = null) {
    const opts = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Ошибка');
    return data;
}

async function loadMe() {
    const data = await api('/api/me');
    currentUser = data.user;
    const box = document.getElementById('authButtons');
    const adminLink = document.getElementById('adminLink');
    const requestsLink = document.getElementById('requestsLink');
    const newLink = document.getElementById('newLink');

    if (currentUser) {
        box.innerHTML = `<span>Привет, <b>${currentUser.login}</b></span> <button onclick="logout()">Выйти</button>`;
        if (currentUser.role_id === 2) {
            adminLink.style.display = 'inline';
            requestsLink.style.display = 'none';
            newLink.style.display = 'none';
        } else {
            adminLink.style.display = 'none';
            requestsLink.style.display = 'inline';
            newLink.style.display = 'inline';
        }
    } else {
        box.innerHTML = `
            <button onclick="showTab('login')">Вход</button>
            <button onclick="showTab('register')">Регистрация</button>
        `;
        adminLink.style.display = 'none';
        requestsLink.style.display = 'inline';
        newLink.style.display = 'inline';
    }
}

async function logout() {
    await api('/api/logout');
    currentUser = null;
    location.reload();
}

function showTab(name) {
    ['home','register','login','requests','new','admin'].forEach(t => {
        const el = document.getElementById('tab-' + t);
        if (el) el.style.display = (t === name) ? 'block' : 'none';
    });

    if (name === 'requests') loadRequests();
    if (name === 'new') loadNewForm();
    if (name === 'admin') loadAdmin();
}

document.addEventListener('DOMContentLoaded', () => {
    loadMe();

    const regForm = document.getElementById('registerForm');
    if (regForm) {
        regForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const errEl = document.getElementById('registerError');
            errEl.textContent = '';
            try {
                await api('/api/register', 'POST', {
                    fio: document.getElementById('regFio').value,
                    login: document.getElementById('regLogin').value,
                    password: document.getElementById('regPassword').value,
                    confirm_password: document.getElementById('regConfirm').value,
                    email: document.getElementById('regEmail').value,
                    phone: document.getElementById('regPhone').value,
                });
                alert('Регистрация успешна! Теперь войдите.');
                showTab('login');
            } catch (err) {
                errEl.textContent = err.message;
            }
        });
    }

    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const errEl = document.getElementById('loginError');
            errEl.textContent = '';
            try {
                await api('/api/login', 'POST', {
                    login: document.getElementById('loginLogin').value,
                    password: document.getElementById('loginPassword').value,
                });
                location.reload();
            } catch (err) {
                errEl.textContent = err.message;
            }
        });
    }

    const newForm = document.getElementById('newRequestForm');
    if (newForm) {
        newForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            try {
                await api('/api/requests', 'POST', {
                    course_id: +document.getElementById('courseId').value,
                    payment_id: +document.getElementById('paymentId').value,
                    data_nach: document.getElementById('dataNach').value,
                });
                alert('Заявка создана!');
                showTab('requests');
            } catch (err) {
                alert(err.message);
            }
        });
    }

    const phoneInput = document.getElementById('regPhone');
    if (phoneInput) {
        phoneInput.addEventListener('input', function () {
            let digits = this.value.replace(/\D/g, '');
            if (digits.startsWith('8')) digits = '7' + digits.substring(1);
            if (digits.length > 11) digits = digits.substring(0, 11);
            let formatted = '';
            if (digits.length > 0) {
                if (digits[0] !== '7') digits = '7' + digits;
                formatted = '+7';
                if (digits.length > 1) formatted += ' (' + digits.substring(1, 4);
                if (digits.length >= 4) formatted += ') ' + digits.substring(4, 7);
                if (digits.length >= 7) formatted += '-' + digits.substring(7, 9);
                if (digits.length >= 9) formatted += '-' + digits.substring(9, 11);
            }
            this.value = formatted;
        });
    }

    const slides = document.querySelectorAll('.slide');
    let idx = 0;
    if (slides.length) {
        setInterval(() => {
            slides[idx].classList.remove('active');
            idx = (idx + 1) % slides.length;
            slides[idx].classList.add('active');
        }, 3000);

        document.querySelector('.slider-prev')?.addEventListener('click', () => {
            slides[idx].classList.remove('active');
            idx = (idx - 1 + slides.length) % slides.length;
            slides[idx].classList.add('active');
        });
        document.querySelector('.slider-next')?.addEventListener('click', () => {
            slides[idx].classList.remove('active');
            idx = (idx + 1) % slides.length;
            slides[idx].classList.add('active');
        });
    }
});

function statusBadge(r) {
    const cls = r.status_id === 1 ? 'badge-new' : r.status_id === 2 ? 'badge-progress' : 'badge-done';
    return `<span class="badge ${cls}">${r.status}</span>`;
}

async function loadRequests(page = 1, status = 0) {
    const box = document.getElementById('requestsList');
    try {
        const data = await api(`/api/requests?page=${page}&status_id=${status}&limit=3`);
        box.innerHTML = data.items.length ? data.items.map(r => `
            <div class="card">
                <h3>Заявка #${r.id}</h3>
                <p>Курс: ${r.course}</p>
                <p>Статус: ${statusBadge(r)}</p>
                <p>Оплата: ${r.payment}</p>
                <p>Дата: ${r.data_nach}</p>
            </div>
        `).join('') : '<p>Заявок нет.</p>';

        if (data.total_pages > 1) {
            let pag = '<div class="pagination">';
            for (let i = 1; i <= data.total_pages; i++) {
                pag += `<button class="${i === data.page ? 'active' : ''}" onclick="loadRequests(${i}, ${status})">${i}</button>`;
            }
            pag += '</div>';
            box.innerHTML += pag;
        }
    } catch (e) {
        box.innerHTML = `<p>${e.message}</p>`;
    }
}

async function loadNewForm() {
    const courses = await api('/api/courses');
    const payments = await api('/api/payments');
    document.getElementById('courseId').innerHTML = courses.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
    document.getElementById('paymentId').innerHTML = payments.map(p => `<option value="${p.id}">${p.method}</option>`).join('');
}

async function loadAdmin(page = 1, status = 0) {
    const box = document.getElementById('adminList');
    try {
        const data = await api(`/api/requests?page=${page}&status_id=${status}&limit=3`);
        box.innerHTML = data.items.map(r => `
            <div class="card">
                <h3>Заявка #${r.id} — ${r.user}</h3>
                <p>Курс: ${r.course}</p>
                <p>Статус: ${statusBadge(r)}</p>
                <select onchange="updateStatus(${r.id}, this.value)">
                    <option value="1" ${r.status_id === 1 ? 'selected' : ''}>Новая</option>
                    <option value="2" ${r.status_id === 2 ? 'selected' : ''}>Идет обучение</option>
                    <option value="3" ${r.status_id === 3 ? 'selected' : ''}>Обучение завершено</option>
                </select>
            </div>
        `).join('');

        if (data.total_pages > 1) {
            let pag = '<div class="pagination">';
            for (let i = 1; i <= data.total_pages; i++) {
                pag += `<button class="${i === data.page ? 'active' : ''}" onclick="loadAdmin(${i}, ${status})">${i}</button>`;
            }
            pag += '</div>';
            box.innerHTML += pag;
        }
    } catch (e) {
        box.innerHTML = `<p>${e.message}</p>`;
    }
}

async function updateStatus(id, statusId) {
    try {
        await api(`/api/requests/${id}/status`, 'PUT', { status_id: +statusId });
        alert('Статус обновлён');
        loadAdmin();
    } catch (e) {
        alert(e.message);
    }
}