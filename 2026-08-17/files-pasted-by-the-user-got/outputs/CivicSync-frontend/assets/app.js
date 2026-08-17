/*
 * CivicSync frontend prototype.
 * The request functions below use browser storage until the FastAPI API is connected.
 * Configure window.CIVICSYNC_API_URL in a production deployment and replace these adapters.
 */
(function () {
  'use strict';

  const demoComplaint = {
    id: 'CS-2026-000231',
    title: 'Water pipeline leakage',
    area: 'Dharampeth, Ward 16 · Nagpur',
    department: 'Water Supply Department',
    status: 'In progress',
    deadline: '19 August 2026',
    priority: 'High'
  };

  function toast(message) {
    let toastNode = document.querySelector('.toast');
    if (!toastNode) {
      toastNode = document.createElement('div');
      toastNode.className = 'toast';
      toastNode.setAttribute('role', 'status');
      document.body.appendChild(toastNode);
    }
    toastNode.textContent = message;
    toastNode.classList.add('show');
    window.clearTimeout(toastNode.timer);
    toastNode.timer = window.setTimeout(() => toastNode.classList.remove('show'), 4200);
  }

  function createId() {
    const count = Number(localStorage.getItem('civicsync-report-count') || '231') + 1;
    localStorage.setItem('civicsync-report-count', String(count));
    return `CS-2026-${String(count).padStart(6, '0')}`;
  }

  function setMenu() {
    const button = document.querySelector('[data-menu]');
    const nav = document.querySelector('.nav-links');
    if (!button || !nav) return;
    button.addEventListener('click', () => {
      nav.classList.toggle('open');
      button.setAttribute('aria-expanded', String(nav.classList.contains('open')));
    });
  }

  function usePromptChips() {
    document.querySelectorAll('[data-prompt]').forEach((chip) => {
      chip.addEventListener('click', () => {
        const input = document.querySelector('[data-ai-query]');
        if (!input) return;
        input.value = chip.dataset.prompt || '';
        input.focus();
      });
    });
  }

  function runAreaAnalysis(query) {
    const text = String(query || '').toLowerCase();
    const water = /(water|pipeline|leak|supply|tap)/.test(text);
    const road = /(road|pothole|street|traffic)/.test(text);
    const sanitation = /(garbage|waste|sanitation|drain|sewage)/.test(text);
    const results = water
      ? {
          field: 'Water supply', score: 87, priority: 'HIGH', color: 'high',
          summary: 'Repeated water-supply reports are concentrated near Dharampeth and nearby wards. A field inspection is recommended before the next service cycle.',
          reasons: ['12 recent reports in the selected area', '4 open reports older than 7 days', 'Possible impact on multiple households'],
          work: 'No verified work-order data connected'
        }
      : road
        ? {
            field: 'Road & traffic', score: 71, priority: 'MEDIUM', color: 'medium',
            summary: 'Reports suggest a recurring road-surface issue around a busy corridor. Review location evidence and prioritise a safety inspection.',
            reasons: ['8 reports in the selected area', '2 reports include safety-related language', 'Reports recur after recent rainfall'],
            work: 'No verified work-order data connected'
          }
        : sanitation
          ? {
              field: 'Sanitation & drainage', score: 76, priority: 'HIGH', color: 'high',
              summary: 'The available sample reports indicate a possible sanitation cluster. A local inspection can help separate collection and drainage issues.',
              reasons: ['10 relevant sample reports', '3 reports awaiting update', 'High geographical concentration in one cluster'],
              work: 'No verified work-order data connected'
            }
          : {
              field: 'Civic infrastructure', score: 54, priority: 'MEDIUM', color: 'medium',
              summary: 'The request has been matched to the CivicSync sample dataset. Add a category and ward to improve the recommendation.',
              reasons: ['Limited location detail in the search', 'Sample reports indicate a possible local pattern', 'No verified work-order data connected'],
              work: 'No verified work-order data connected'
            };

    const result = document.querySelector('[data-ai-result]');
    if (!result) return;
    result.querySelector('[data-result-field]').textContent = results.field;
    result.querySelector('[data-result-score]').textContent = results.score;
    result.querySelector('[data-result-priority]').textContent = results.priority;
    result.querySelector('[data-result-priority]').className = `badge ${results.color}`;
    result.querySelector('[data-result-summary]').textContent = results.summary;
    result.querySelector('[data-result-work]').textContent = results.work;
    result.querySelector('[data-result-reasons]').innerHTML = results.reasons.map((reason) => `<div class="reason">${reason}</div>`).join('');
    result.classList.add('show');
    result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function setAiSearch() {
    const form = document.querySelector('[data-ai-form]');
    if (!form) return;
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      runAreaAnalysis(form.querySelector('[data-ai-query]').value);
    });
  }

  function setComplaintForm() {
    const form = document.querySelector('[data-complaint-form]');
    if (!form) return;
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const id = createId();
      const formData = new FormData(form);
      const report = {
        ...demoComplaint,
        id,
        title: formData.get('description') || demoComplaint.title,
        area: `${formData.get('area') || 'Nagpur'}, Ward ${formData.get('ward') || '—'} · Nagpur`,
        category: formData.get('category'),
        severity: formData.get('severity'),
        createdAt: new Date().toISOString()
      };
      localStorage.setItem('civicsync-last-report', JSON.stringify(report));
      const confirmation = document.querySelector('[data-submission-confirmation]');
      if (confirmation) {
        confirmation.innerHTML = `<strong>Report saved for backend submission.</strong><br>Your reference is <span class="mono">${id}</span>. The frontend will send this report to the CivicSync API when it is connected.`;
        confirmation.hidden = false;
        confirmation.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
      toast(`Reference ${id} created. This is a local frontend preview until the API is connected.`);
      form.reset();
    });
  }

  function getReport(input) {
    const saved = JSON.parse(localStorage.getItem('civicsync-last-report') || 'null');
    const reference = String(input || '').trim().toUpperCase();
    return saved && saved.id === reference ? saved : demoComplaint;
  }

  function setTracking() {
    const form = document.querySelector('[data-track-form]');
    if (!form) return;
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const result = document.querySelector('[data-track-result]');
      const report = getReport(form.querySelector('input').value);
      result.querySelector('[data-case-id]').textContent = report.id;
      result.querySelector('[data-case-title]').textContent = report.title;
      result.querySelector('[data-case-area]').textContent = report.area;
      result.querySelector('[data-case-department]').textContent = report.department;
      result.querySelector('[data-case-deadline]').textContent = report.deadline;
      result.querySelector('[data-case-status]').textContent = report.status;
      result.classList.add('show');
    });
  }

  function actionButtons() {
    document.querySelectorAll('[data-demo-action]').forEach((button) => {
      button.addEventListener('click', () => toast(button.dataset.demoAction || 'This action will be available when the CivicSync API is connected.'));
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    setMenu();
    usePromptChips();
    setAiSearch();
    setComplaintForm();
    setTracking();
    actionButtons();
  });
}());
