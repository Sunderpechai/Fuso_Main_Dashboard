const API_URL = '/api';
let charts = {};
let currentPage = 'dashboard';

function getToken() {
    return localStorage.getItem('token');
}

function getHeaders() {
    return {
        'Authorization': `Bearer ${getToken()}`,
        'Content-Type': 'application/json'
    };
}

function checkAuth() {
    if (!getToken()) {
        window.location.href = '/login';
    }
    const user = JSON.parse(localStorage.getItem('user') || '{}');
    if (user.name) {
        document.getElementById('user-name').textContent = user.name;
        document.getElementById('user-role').textContent = user.role;
        document.getElementById('user-initial').textContent = user.name.charAt(0).toUpperCase();
    }
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/login';
}

function init() {
    checkAuth();
    initClock();
    initDates();
    loadPlants();
    loadDashboard();
    
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            showPage(this.dataset.page);
        });
    });
}

function initClock() {
    setInterval(() => {
        const now = new Date();
        document.getElementById('clock').textContent = now.toLocaleTimeString();
    }, 1000);
}

function initDates() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('filter-date').value = today;
    document.getElementById('report-from').value = new Date(Date.now() - 30*24*60*60*1000).toISOString().split('T')[0];
    document.getElementById('report-to').value = today;
    document.querySelector('input[name="date"]').value = today;
}

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('-translate-x-full');
}

function showPage(page) {
    currentPage = page;
    document.querySelectorAll('.page-content').forEach(p => p.classList.add('hidden'));
    document.getElementById(`page-${page}`).classList.remove('hidden');
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('bg-blue-600', 'text-white');
        if (item.dataset.page === page) {
            item.classList.add('bg-blue-600', 'text-white');
        }
    });
    
    if (page === 'dashboard') loadDashboard();
    else if (page === 'plants') loadPlantsTable();
    else if (page === 'meters') loadMetersTable();
    else if (page === 'readings') loadReadings();
    else if (page === 'production') loadProduction();
    else if (page === 'reports') loadReportSummary();
}

// Dashboard
async function loadDashboard() {
    const date = document.getElementById('filter-date').value;
    const plantId = document.getElementById('filter-plant').value;
    
    try {
        const summaryRes = await fetch(`${API_URL}/dashboard/summary?date=${date}${plantId ? '&plant_id=' + plantId : ''}`, { headers: getHeaders() });
        const summary = await summaryRes.json();
        
        document.getElementById('kpi-total-energy').textContent = summary.total_energy_today?.toLocaleString() || 0;
        document.getElementById('kpi-mtd-energy').textContent = summary.mtd_energy?.toLocaleString() || 0;
        document.getElementById('kpi-utilities').textContent = summary.utilities_consumption?.toLocaleString() || 0;
        document.getElementById('kpi-production').textContent = summary.total_production?.toLocaleString() || 0;
        document.getElementById('kpi-efficiency').textContent = summary.energy_per_unit?.toFixed(4) || 0;
        
        loadCharts(plantId);
    } catch (err) {
        console.error('Error loading dashboard:', err);
    }
}

async function loadCharts(plantId) {
    const fromDate = document.getElementById('report-from').value;
    const toDate = document.getElementById('report-to').value;
    
    try {
        const res = await fetch(`${API_URL}/dashboard/charts?from_date=${fromDate}&to_date=${toDate}${plantId ? '&plant_id=' + plantId : ''}`, { headers: getHeaders() });
        const data = await res.json();
        
        renderDailyChart(data.daily_trend);
        renderPlantChart(data.plant_comparison);
        renderUtilitiesChart(data.utilities);
        renderEfficiencyChart(data.efficiency);
    } catch (err) {
        console.error('Error loading charts:', err);
    }
}

function renderDailyChart(data) {
    const options = {
        series: [{ name: 'Energy (kWh)', data: data.map(d => d.consumption) }],
        chart: { type: 'area', height: 280, toolbar: { show: false } },
        colors: ['#4F46E5'],
        fill: { type: 'gradient', gradient: { shadeIntensity: 1, opacityFrom: 0.4, opacityTo: 0.1 } },
        stroke: { curve: 'smooth', width: 2 },
        xaxis: { categories: data.map(d => d.date), labels: { rotate: -45 } },
        tooltip: { y: { formatter: val => val.toFixed(2) + ' kWh' } }
    };
    
    if (charts.daily) charts.daily.destroy();
    charts.daily = new ApexCharts(document.querySelector('#chart-daily'), options);
    charts.daily.render();
}

function renderPlantChart(data) {
    const options = {
        series: [{ name: 'Energy (kWh)', data: data.map(d => d.consumption) }],
        chart: { type: 'bar', height: 280, toolbar: { show: false } },
        colors: ['#10B981'],
        plotOptions: { bar: { borderRadius: 4 } },
        xaxis: { categories: data.map(d => d.name) },
        tooltip: { y: { formatter: val => val.toFixed(2) + ' kWh' } }
    };
    
    if (charts.plant) charts.plant.destroy();
    charts.plant = new ApexCharts(document.querySelector('#chart-plant'), options);
    charts.plant.render();
}

function renderUtilitiesChart(data) {
    const options = {
        series: data.map(d => d.consumption),
        chart: { type: 'donut', height: 280 },
        labels: data.map(d => d.name),
        colors: ['#F59E0B', '#EF4444', '#8B5CF6', '#EC4899'],
        legend: { position: 'bottom' },
        plotOptions: { pie: { donut: { size: '65%' } } }
    };
    
    if (charts.utilities) charts.utilities.destroy();
    charts.utilities = new ApexCharts(document.querySelector('#chart-utilities'), options);
    charts.utilities.render();
}

function renderEfficiencyChart(data) {
    const options = {
        series: [
            { name: 'Energy', data: data.map(d => d.energy) },
            { name: 'Production', data: data.map(d => d.production) }
        ],
        chart: { type: 'line', height: 280, toolbar: { show: false } },
        colors: ['#4F46E5', '#10B981'],
        stroke: { curve: 'smooth', width: 2 },
        xaxis: { categories: data.map(d => d.date), labels: { rotate: -45 } },
        legend: { position: 'bottom' }
    };
    
    if (charts.efficiency) charts.efficiency.destroy();
    charts.efficiency = new ApexCharts(document.querySelector('#chart-efficiency'), options);
    charts.efficiency.render();
}

// Plants
async function loadPlants() {
    try {
        const res = await fetch(`${API_URL}/plants`, { headers: getHeaders() });
        const plants = await res.json();
        
        const select = document.getElementById('filter-plant');
        select.innerHTML = '<option value="">All Plants</option>';
        plants.forEach(p => {
            select.innerHTML += `<option value="${p.id}">${p.name}</option>`;
        });
        
        const meterSelect = document.querySelector('select[name="meter_id"]');
        if (meterSelect) {
            const meterRes = await fetch(`${API_URL}/meters`, { headers: getHeaders() });
            const meters = await meterRes.json();
            meterSelect.innerHTML = '';
            meters.forEach(m => {
                meterSelect.innerHTML += `<option value="${m.id}">${m.plant_name} - ${m.name}</option>`;
            });
        }
        
        const prodSelect = document.querySelector('select[name="plant_id"]');
        if (prodSelect) {
            prodSelect.innerHTML = '';
            plants.forEach(p => {
                prodSelect.innerHTML += `<option value="${p.id}">${p.name}</option>`;
            });
        }
        
        return plants;
    } catch (err) {
        console.error('Error loading plants:', err);
        return [];
    }
}

async function loadPlantsTable() {
    const plants = await loadPlants();
    const tbody = document.getElementById('plants-table');
    tbody.innerHTML = plants.map(p => `
        <tr class="border-b border-slate-100 hover:bg-slate-50">
            <td class="py-3 px-4 font-medium">${p.name}</td>
            <td class="py-3 px-4">${p.code}</td>
            <td class="py-3 px-4">${p.location || '-'}</td>
            <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${p.status === 'active' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}">${p.status}</span></td>
            <td class="py-3 px-4">
                <button onclick="editPlant(${p.id})" class="text-blue-600 hover:text-blue-800 mr-2">Edit</button>
                <button onclick="deletePlant(${p.id})" class="text-red-600 hover:text-red-800">Delete</button>
            </td>
        </tr>
    `).join('');
}

// Meters
async function loadMetersTable() {
    try {
        const res = await fetch(`${API_URL}/meters`, { headers: getHeaders() });
        const meters = await res.json();
        
        const tbody = document.getElementById('meters-table');
        tbody.innerHTML = meters.map(m => `
            <tr class="border-b border-slate-100 hover:bg-slate-50">
                <td class="py-3 px-4 font-medium">${m.name}</td>
                <td class="py-3 px-4">${m.plant_name || '-'}</td>
                <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${m.type === 'main' ? 'bg-blue-100 text-blue-700' : 'bg-purple-100 text-purple-700'}">${m.type}</span></td>
                <td class="py-3 px-4">${m.unit}</td>
                <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${m.status === 'active' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}">${m.status}</span></td>
                <td class="py-3 px-4">
                    <button onclick="editMeter(${m.id})" class="text-blue-600 hover:text-blue-800 mr-2">Edit</button>
                    <button onclick="deleteMeter(${m.id})" class="text-red-600 hover:text-red-800">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading meters:', err);
    }
}

// Readings
async function loadReadings() {
    try {
        const res = await fetch(`${API_URL}/readings?from_date=${new Date(Date.now() - 7*24*60*60*1000).toISOString().split('T')[0]}`, { headers: getHeaders() });
        const readings = await res.json();
        
        const tbody = document.getElementById('readings-table');
        tbody.innerHTML = readings.map(r => `
            <tr class="border-b border-slate-100 hover:bg-slate-50">
                <td class="py-3 px-4">${r.date}</td>
                <td class="py-3 px-4">${r.plant_name}</td>
                <td class="py-3 px-4">${r.meter_name}</td>
                <td class="py-3 px-4">${r.opening}</td>
                <td class="py-3 px-4">${r.closing}</td>
                <td class="py-3 px-4 font-semibold text-blue-600">${r.consumption}</td>
                <td class="py-3 px-4">${r.shift}</td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading readings:', err);
    }
}

async function submitReading(e) {
    e.preventDefault();
    const form = e.target;
    const data = {
        date: form.date.value,
        meter_id: parseInt(form.meter_id.value),
        opening: parseFloat(form.opening.value),
        closing: parseFloat(form.closing.value),
        shift: form.shift.value,
        notes: form.notes.value
    };
    
    try {
        const res = await fetch(`${API_URL}/readings`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            alert('Reading submitted successfully!');
            form.reset();
            initDates();
            loadReadings();
        } else {
            const err = await res.json();
            alert('Error: ' + err.error);
        }
    } catch (err) {
        alert('Error submitting reading');
    }
}

// Production
async function loadProduction() {
    try {
        const res = await fetch(`${API_URL}/production?from_date=${new Date(Date.now() - 7*24*60*60*1000).toISOString().split('T')[0]}`, { headers: getHeaders() });
        const data = await res.json();
        
        const tbody = document.getElementById('production-table');
        tbody.innerHTML = data.map(p => `
            <tr class="border-b border-slate-100 hover:bg-slate-50">
                <td class="py-3 px-4">${p.date}</td>
                <td class="py-3 px-4">${p.plant_name}</td>
                <td class="py-3 px-4 font-semibold text-green-600">${p.quantity}</td>
                <td class="py-3 px-4">${p.shift}</td>
                <td class="py-3 px-4">${p.notes || '-'}</td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading production:', err);
    }
}

async function submitProduction(e) {
    e.preventDefault();
    const form = e.target;
    const data = {
        date: form.date.value,
        plant_id: parseInt(form.plant_id.value),
        quantity: parseFloat(form.quantity.value),
        shift: form.shift.value,
        notes: form.notes.value
    };
    
    try {
        const res = await fetch(`${API_URL}/production`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            alert('Production submitted successfully!');
            form.reset();
            initDates();
            loadProduction();
        } else {
            const err = await res.json();
            alert('Error: ' + err.error);
        }
    } catch (err) {
        alert('Error submitting production');
    }
}

// Reports
async function loadReportSummary() {
    const fromDate = document.getElementById('report-from').value;
    const toDate = document.getElementById('report-to').value;
    
    try {
        const res = await fetch(`${API_URL}/reports/summary?from_date=${fromDate}&to_date=${toDate}`, { headers: getHeaders() });
        const data = await res.json();
        
        document.getElementById('summary-energy').textContent = data.total_energy?.toLocaleString() || 0;
        document.getElementById('summary-production').textContent = data.total_production?.toLocaleString() || 0;
        document.getElementById('summary-efficiency').textContent = data.efficiency?.toFixed(4) || 0;
        document.getElementById('summary-readings').textContent = data.readings_count || 0;
    } catch (err) {
        console.error('Error loading report summary:', err);
    }
}

function exportReport() {
    const fromDate = document.getElementById('report-from').value;
    const toDate = document.getElementById('report-to').value;
    const type = document.getElementById('report-type').value;
    
    window.open(`${API_URL}/reports/export?type=${type}&from_date=${fromDate}&to_date=${toDate}`, '_blank');
}

// Modal functions
function showModal(title, content) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-content').innerHTML = content;
    document.getElementById('modal-overlay').classList.remove('hidden');
}

function closeModal() {
    document.getElementById('modal-overlay').classList.add('hidden');
}

async function showPlantModal(id = null) {
    let plants = await loadPlants();
    let plant = id ? plants.find(p => p.id === id) : null;
    
    const content = `
        <form onsubmit="submitPlant(event, ${id || 'null'})">
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Plant Name</label>
                <input type="text" name="name" class="w-full border border-slate-200 rounded-lg px-3 py-2" value="${plant?.name || ''}" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Code</label>
                <input type="text" name="code" class="w-full border border-slate-200 rounded-lg px-3 py-2" value="${plant?.code || ''}" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Location</label>
                <input type="text" name="location" class="w-full border border-slate-200 rounded-lg px-3 py-2" value="${plant?.location || ''}">
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Status</label>
                <select name="status" class="w-full border border-slate-200 rounded-lg px-3 py-2">
                    <option value="active" ${plant?.status === 'active' ? 'selected' : ''}>Active</option>
                    <option value="inactive" ${plant?.status === 'inactive' ? 'selected' : ''}>Inactive</option>
                </select>
            </div>
            <div class="flex gap-2 justify-end">
                <button type="button" onclick="closeModal()" class="px-4 py-2 border border-slate-200 rounded-lg text-sm">Cancel</button>
                <button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm">Save</button>
            </div>
        </form>
    `;
    showModal(id ? 'Edit Plant' : 'Add Plant', content);
}

async function submitPlant(e, id) {
    e.preventDefault();
    const form = e.target;
    const data = {
        name: form.name.value,
        code: form.code.value,
        location: form.location.value,
        status: form.status.value
    };
    
    try {
        const method = id ? 'PUT' : 'POST';
        const url = id ? `${API_URL}/plants/${id}` : `${API_URL}/plants`;
        
        const res = await fetch(url, {
            method: method,
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            closeModal();
            loadPlantsTable();
            loadPlants();
        } else {
            const err = await res.json();
            alert('Error: ' + (err.error || 'Failed to save plant'));
        }
    } catch (err) {
        alert('Error saving plant');
    }
}

async function editPlant(id) {
    showPlantModal(id);
}

async function deletePlant(id) {
    if (!confirm('Are you sure you want to delete this plant?')) return;
    
    try {
        const res = await fetch(`${API_URL}/plants/${id}`, {
            method: 'DELETE',
            headers: getHeaders()
        });
        
        if (res.ok) {
            loadPlantsTable();
            loadPlants();
        } else {
            alert('Error deleting plant');
        }
    } catch (err) {
        alert('Error deleting plant');
    }
}

async function showMeterModal(id = null) {
    const plants = await loadPlants();
    let meters = [];
    try {
        const res = await fetch(`${API_URL}/meters`, { headers: getHeaders() });
        meters = await res.json();
    } catch (e) {}
    
    let meter = id ? meters.find(m => m.id === id) : null;
    
    const content = `
        <form onsubmit="submitMeter(event, ${id || 'null'})">
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Meter Name</label>
                <input type="text" name="name" class="w-full border border-slate-200 rounded-lg px-3 py-2" value="${meter?.name || ''}" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Plant</label>
                <select name="plant_id" class="w-full border border-slate-200 rounded-lg px-3 py-2" required>
                    ${plants.map(p => `<option value="${p.id}" ${meter?.plant_id === p.id ? 'selected' : ''}>${p.name}</option>`).join('')}
                </select>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Type</label>
                <select name="type" class="w-full border border-slate-200 rounded-lg px-3 py-2">
                    <option value="main" ${meter?.type === 'main' ? 'selected' : ''}>Main</option>
                    <option value="utility" ${meter?.type === 'utility' ? 'selected' : ''}>Utility</option>
                </select>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Unit</label>
                <input type="text" name="unit" class="w-full border border-slate-200 rounded-lg px-3 py-2" value="${meter?.unit || 'kWh'}" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Status</label>
                <select name="status" class="w-full border border-slate-200 rounded-lg px-3 py-2">
                    <option value="active" ${meter?.status === 'active' ? 'selected' : ''}>Active</option>
                    <option value="inactive" ${meter?.status === 'inactive' ? 'selected' : ''}>Inactive</option>
                </select>
            </div>
            <div class="flex gap-2 justify-end">
                <button type="button" onclick="closeModal()" class="px-4 py-2 border border-slate-200 rounded-lg text-sm">Cancel</button>
                <button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm">Save</button>
            </div>
        </form>
    `;
    showModal(id ? 'Edit Meter' : 'Add Meter', content);
}

async function submitMeter(e, id) {
    e.preventDefault();
    const form = e.target;
    const data = {
        name: form.name.value,
        plant_id: parseInt(form.plant_id.value),
        type: form.type.value,
        unit: form.unit.value,
        status: form.status.value
    };
    
    try {
        const method = id ? 'PUT' : 'POST';
        const url = id ? `${API_URL}/meters/${id}` : `${API_URL}/meters`;
        
        const res = await fetch(url, {
            method: method,
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            closeModal();
            loadMetersTable();
        } else {
            const err = await res.json();
            alert('Error: ' + (err.error || 'Failed to save meter'));
        }
    } catch (err) {
        alert('Error saving meter');
    }
}

async function editMeter(id) {
    showMeterModal(id);
}

async function deleteMeter(id) {
    if (!confirm('Are you sure you want to delete this meter?')) return;
    
    try {
        const res = await fetch(`${API_URL}/meters/${id}`, {
            method: 'DELETE',
            headers: getHeaders()
        });
        
        if (res.ok) {
            loadMetersTable();
        } else {
            alert('Error deleting meter');
        }
    } catch (err) {
        alert('Error deleting meter');
    }
}

// Settings Functions
async function loadSettings() {
    try {
        const res = await fetch(`${API_URL}/settings/all`, { headers: getHeaders() });
        const settings = await res.json();
        
        document.getElementById('company_name').value = settings.company_name || '';
        document.getElementById('tariff_rate').value = settings.tariff_rate || '';
        document.getElementById('currency').value = settings.currency || 'INR';
        document.getElementById('alert_email').value = settings.alert_email || '';
        document.getElementById('high_consumption_threshold').value = settings.high_consumption_threshold || '';
        document.getElementById('low_power_factor_threshold').value = settings.low_power_factor_threshold || '';
    } catch (err) {
        console.error('Error loading settings:', err);
    }
}

async function saveSettings(e) {
    e.preventDefault();
    const data = {
        company_name: document.getElementById('company_name').value,
        tariff_rate: document.getElementById('tariff_rate').value,
        currency: document.getElementById('currency').value,
        alert_email: document.getElementById('alert_email').value
    };
    
    try {
        const res = await fetch(`${API_URL}/settings/update`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        if (res.ok) alert('Settings saved successfully!');
    } catch (err) {
        alert('Error saving settings');
    }
}

async function saveAlertSettings(e) {
    e.preventDefault();
    const data = {
        high_consumption_threshold: document.getElementById('high_consumption_threshold').value,
        low_power_factor_threshold: document.getElementById('low_power_factor_threshold').value
    };
    
    try {
        const res = await fetch(`${API_URL}/settings/update`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        if (res.ok) alert('Alert thresholds saved successfully!');
    } catch (err) {
        alert('Error saving thresholds');
    }
}

async function loadUsers() {
    try {
        const res = await fetch(`${API_URL}/settings/users`, { headers: getHeaders() });
        const users = await res.json();
        
        document.getElementById('users-table').innerHTML = users.map(u => `
            <tr class="border-b border-slate-100 hover:bg-slate-50">
                <td class="py-3 px-4 font-medium">${u.name}</td>
                <td class="py-3 px-4">${u.email}</td>
                <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${u.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'}">${u.role}</span></td>
                <td class="py-3 px-4">
                    <button onclick="deleteUser(${u.id})" class="text-red-600 hover:text-red-800">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading users:', err);
    }
}

function showUserModal() {
    const content = `
        <form onsubmit="submitUser(event)">
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Name</label>
                <input type="text" name="name" class="w-full border border-slate-200 rounded-lg px-3 py-2" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Email</label>
                <input type="email" name="email" class="w-full border border-slate-200 rounded-lg px-3 py-2" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Password</label>
                <input type="password" name="password" class="w-full border border-slate-200 rounded-lg px-3 py-2" required>
            </div>
            <div class="mb-4">
                <label class="block text-sm font-medium text-slate-600 mb-1">Role</label>
                <select name="role" class="w-full border border-slate-200 rounded-lg px-3 py-2">
                    <option value="operator">Operator</option>
                    <option value="manager">Manager</option>
                    <option value="admin">Admin</option>
                </select>
            </div>
            <div class="flex gap-2 justify-end">
                <button type="button" onclick="closeModal()" class="px-4 py-2 border border-slate-200 rounded-lg text-sm">Cancel</button>
                <button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm">Save</button>
            </div>
        </form>
    `;
    showModal('Add User', content);
}

async function submitUser(e) {
    e.preventDefault();
    const form = e.target;
    const data = {
        name: form.name.value,
        email: form.email.value,
        password: form.password.value,
        role: form.role.value
    };
    
    try {
        const res = await fetch(`${API_URL}/settings/users`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify(data)
        });
        
        if (res.ok) {
            closeModal();
            loadUsers();
        } else {
            const err = await res.json();
            alert('Error: ' + (err.error || 'Failed to save user'));
        }
    } catch (err) {
        alert('Error saving user');
    }
}

async function deleteUser(id) {
    if (!confirm('Are you sure you want to delete this user?')) return;
    
    try {
        const res = await fetch(`${API_URL}/settings/users/${id}`, {
            method: 'DELETE',
            headers: getHeaders()
        });
        
        if (res.ok) loadUsers();
        else alert('Error deleting user');
    } catch (err) {
        alert('Error deleting user');
    }
}

async function loadAlerts() {
    try {
        const res = await fetch(`${API_URL}/settings/alerts`, { headers: getHeaders() });
        const alerts = await res.json();
        
        document.getElementById('alerts-table').innerHTML = alerts.length ? alerts.map(a => `
            <tr class="border-b border-slate-100 hover:bg-slate-50">
                <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${a.alert_type === 'high_consumption' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'}">${a.alert_type}</span></td>
                <td class="py-3 px-4">${a.plant_name || '-'}</td>
                <td class="py-3 px-4 text-sm">${a.message}</td>
                <td class="py-3 px-4"><span class="px-2 py-1 rounded-full text-xs ${a.status === 'active' ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'}">${a.status}</span></td>
                <td class="py-3 px-4 text-sm text-slate-500">${new Date(a.created_at).toLocaleString()}</td>
                <td class="py-3 px-4">
                    ${a.status === 'active' ? `<button onclick="acknowledgeAlert(${a.id})" class="text-blue-600 hover:text-blue-800">Acknowledge</button>` : '-'}
                </td>
            </tr>
        `).join('') : '<tr><td colspan="6" class="py-4 text-center text-slate-500">No alerts found</td></tr>';
    } catch (err) {
        console.error('Error loading alerts:', err);
    }
}

async function acknowledgeAlert(id) {
    try {
        await fetch(`${API_URL}/settings/alerts/${id}/acknowledge`, {
            method: 'POST',
            headers: getHeaders()
        });
        loadAlerts();
    } catch (err) {
        alert('Error acknowledging alert');
    }
}

async function checkAlerts() {
    try {
        const threshold = document.getElementById('high_consumption_threshold').value || 1000;
        const res = await fetch(`${API_URL}/settings/alerts/check`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ threshold: parseFloat(threshold) })
        });
        const data = await res.json();
        alert(data.message);
        loadAlerts();
    } catch (err) {
        alert('Error checking alerts');
    }
}

// Override showPage to load settings/alerts data
const originalShowPage = showPage;
showPage = function(page) {
    originalShowPage(page);
    if (page === 'settings') {
        loadSettings();
        loadUsers();
    }
    if (page === 'alerts') {
        loadAlerts();
    }
};

document.addEventListener('DOMContentLoaded', init);
