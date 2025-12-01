// API Helper Functions

async function apiGet(endpoint) {
    const response = await fetch(`http://localhost:8000${endpoint}`, {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
        }
    });
    
    if (!response.ok) {
        throw new Error(`API Error: ${response.status}`);
    }
    
    return response.json();
}

async function apiPost(endpoint, data) {
    const response = await fetch(`http://localhost:8000${endpoint}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    });
    
    if (!response.ok) {
        throw new Error(`API Error: ${response.status}`);
    }
    
    return response.json();
}

// Simple Gantt renderer (pure HTML/CSS)
function drawGantt(schedule, containerElem) {
    if (!containerElem) return;
    if (!Array.isArray(schedule) || schedule.length === 0) {
        containerElem.innerHTML = '<p>No schedule data to display</p>';
        return;
    }

    // parse dates
    const items = schedule.map(s => ({
        id: s.task_id || s.id || s.taskId || null,
        title: s.title || 'Task',
        start: new Date(s.scheduled_start),
        end: new Date(s.scheduled_end)
    }));

    const minStart = new Date(Math.min(...items.map(i => i.start.getTime())));
    const maxEnd = new Date(Math.max(...items.map(i => i.end.getTime())));
    const totalMs = maxEnd - minStart || 1;

    // Build HTML
    let html = '<div class="gantt-wrapper">';
    for (const it of items) {
        const leftPct = ((it.start - minStart) / totalMs) * 100;
        const widthPct = ((it.end - it.start) / totalMs) * 100;

        html += `
        <div class="gantt-row">
            <div class="gantt-label">${escapeHtml(it.title)}</div>
            <div class="gantt-bar-wrap">
                <div class="gantt-bar" style="left: ${leftPct}%; width: ${widthPct}%;" title="${it.title}: ${it.start.toLocaleString()} - ${it.end.toLocaleString()}"></div>
            </div>
            <div class="gantt-dates">${it.start.toLocaleString()} → ${it.end.toLocaleString()}</div>
        </div>`;
    }
    html += '</div>';

    containerElem.innerHTML = html;
    // keep last rendered schedule for exports
    lastRenderedSchedule = schedule;

    // If frappe gantt is available, render interactive gantt
    if (typeof Gantt !== 'undefined') {
        try {
            const tasks = schedule.map(s => ({
                id: String(s.task_id || s.id || Math.random()),
                name: s.title || 'Task',
                start: (new Date(s.scheduled_start)).toISOString().slice(0,10),
                end: (new Date(s.scheduled_end)).toISOString().slice(0,10),
                progress: 0
            }));

            // clear container and create canvas
            containerElem.innerHTML = '<svg id="frappe_gantt_svg"></svg>';
            const svg = document.getElementById('frappe_gantt_svg');
            const gantt = new Gantt(svg, tasks, {
                on_date_change: (task, start, end) => {
                    // send update to backend
                    apiPost('/updateSchedule', {
                        task_id: task.id,
                        scheduled_start: new Date(start).toISOString(),
                        scheduled_end: new Date(end).toISOString()
                    }).catch(err => console.error('Schedule update failed', err));
                },
                view_mode: 'Day'
            });
        } catch (e) {
            // if interactive gantt fails, ignore
            console.error('Frappe Gantt render error', e);
        }
    }
}

function escapeHtml(str) {
    return String(str).replace(/[&<>"'`]/g, function (s) {
        return ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;',
            '`': '&#96;'
        })[s];
    });
}

// Zoom control: scale gantt horizontally
function setGanttZoom(value) {
    const container = document.getElementById('ganttContainer');
    if (!container) return;
    container.style.transformOrigin = 'left center';
    container.style.transform = `scaleX(${value})`;
}

// Export helpers
let lastRenderedSchedule = null;

function exportGanttCSV() {
    const schedule = lastRenderedSchedule || [];
    if (!schedule.length) return alert('No schedule to export');
    const rows = ['task_id,title,scheduled_start,scheduled_end'];
    for (const s of schedule) {
        rows.push(`${s.task_id || ''},"${(s.title||'').replace(/"/g,'""')}",${s.scheduled_start},${s.scheduled_end}`);
    }
    const csv = rows.join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gantt_schedule.csv';
    a.click();
    URL.revokeObjectURL(url);
}

function exportGanttJSON() {
    const schedule = lastRenderedSchedule || [];
    if (!schedule.length) return alert('No schedule to export');
    const data = JSON.stringify(schedule, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gantt_schedule.json';
    a.click();
    URL.revokeObjectURL(url);
}

async function exportGanttPNG() {
    const container = document.getElementById('ganttContainer');
    if (!container) return alert('No gantt to export');
    if (typeof html2canvas === 'undefined') {
        return alert('html2canvas not loaded; cannot export PNG');
    }
    const canvas = await html2canvas(container, { backgroundColor: '#ffffff' });
    const url = canvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gantt.png';
    a.click();
}
