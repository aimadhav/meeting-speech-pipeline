// Audio File Platform - Modern Interactive Dashboard Frontend

let currentSessionId = null;
let activeSourceTab = 'source-upload';

// Upload & Recording State
let uploadedFileData = null;
let mediaRecorder = null;
let mediaStream = null;
let recordedChunks = [];
let recordedAudioBase64 = null;
let recordTimerInterval = null;
let recordSeconds = 0;

document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initModal();
  initSourceTabs();
  initDropzone();
  initMicRecorder();
  loadSystemStatus();
  loadSessions();

  const generateBtn = document.getElementById('btn-generate-sample');
  if (generateBtn) generateBtn.addEventListener('click', handleGenerateSample);

  const ingestForm = document.getElementById('ingest-form');
  if (ingestForm) ingestForm.addEventListener('submit', handleIngestForm);

  const queryForm = document.getElementById('chat-query-form');
  if (queryForm) queryForm.addEventListener('submit', handleChatQuery);

  const searchInput = document.getElementById('session-search-input');
  if (searchInput) searchInput.addEventListener('input', handleSessionSearch);
});

// Tab Navigation for Session View (Transcript / Insights / Summary / Ask AI)
function initTabs() {
  const tabButtons = document.querySelectorAll('.tab-btn');
  tabButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      tabButtons.forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));

      btn.classList.add('active');
      const target = btn.getAttribute('data-tab');
      const pane = document.getElementById(target);
      if (pane) pane.classList.add('active');
    });
  });
}

// Modal handling & Top Nav Actions
function initModal() {
  const modal = document.getElementById('ingest-modal');
  const openBtn = document.getElementById('btn-open-ingest-modal');
  const recordNavBtn = document.getElementById('btn-record-mic');
  const closeBtn = document.getElementById('btn-close-modal');
  const cancelBtn = document.getElementById('btn-cancel-ingest');

  if (openBtn) {
    openBtn.addEventListener('click', () => {
      modal.style.display = 'flex';
      switchSourceTab('source-upload');
    });
  }

  if (recordNavBtn) {
    recordNavBtn.addEventListener('click', () => {
      modal.style.display = 'flex';
      switchSourceTab('source-mic');
    });
  }

  if (closeBtn) closeBtn.addEventListener('click', closeModal);
  if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

  // Close on backdrop click
  window.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });
}

function closeModal() {
  const modal = document.getElementById('ingest-modal');
  if (modal) modal.style.display = 'none';
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    stopRecording();
  }
}

// Modal Source Tab Switcher
function initSourceTabs() {
  const tabs = document.querySelectorAll('.source-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      const sourceId = tab.getAttribute('data-source');
      switchSourceTab(sourceId);
    });
  });
}

function switchSourceTab(sourceId) {
  activeSourceTab = sourceId;
  document.querySelectorAll('.source-tab').forEach(t => {
    t.classList.toggle('active', t.getAttribute('data-source') === sourceId);
  });
  document.querySelectorAll('.source-pane').forEach(p => {
    p.classList.toggle('active', p.id === sourceId);
  });
}

// Drag-and-drop & File Upload Handling
function initDropzone() {
  const dropzone = document.getElementById('audio-dropzone');
  const fileInput = document.getElementById('file-input');
  const clearBtn = document.getElementById('btn-clear-file');

  if (!dropzone || !fileInput) return;

  // Click dropzone to open file picker
  dropzone.addEventListener('click', (e) => {
    if (e.target !== clearBtn) {
      fileInput.click();
    }
  });

  // Drag over / leave effects
  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('dragover');
    });
  });

  // Drop event
  dropzone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;
    if (files && files.length > 0) {
      processSelectedFile(files[0]);
    }
  });

  // File input change
  fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      processSelectedFile(e.target.files[0]);
    }
  });

  // Clear selected file
  if (clearBtn) {
    clearBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      resetUploadedFile();
    });
  }
}

function processSelectedFile(file) {
  const maxBytes = 25 * 1024 * 1024; // 25 MB
  if (file.size > maxBytes) {
    alert(`File is too large (${(file.size / (1024 * 1024)).toFixed(1)} MB). Maximum allowed size is 25 MB.`);
    return;
  }

  const reader = new FileReader();
  reader.onload = (event) => {
    uploadedFileData = {
      filename: file.name,
      base64: event.target.result,
      size: file.size,
    };

    // Update UI indicator
    const indicator = document.getElementById('selected-file-indicator');
    const label = document.getElementById('file-name-label');
    if (indicator && label) {
      const sizeStr = (file.size / (1024 * 1024)).toFixed(2) + ' MB';
      label.textContent = `Selected: ${file.name} (${sizeStr})`;
      indicator.style.display = 'flex';
    }

    // Prepopulate session title if default
    const titleInput = document.getElementById('ingest-session-title');
    if (titleInput && (!titleInput.value || titleInput.value === 'Executive Strategy Sync')) {
      titleInput.value = file.name.replace(/\.[^/.]+$/, '').replace(/[_-]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    }
  };
  reader.readAsDataURL(file);
}

function resetUploadedFile() {
  uploadedFileData = null;
  const fileInput = document.getElementById('file-input');
  if (fileInput) fileInput.value = '';
  const indicator = document.getElementById('selected-file-indicator');
  if (indicator) indicator.style.display = 'none';
}

// Live Microphone Recording using MediaRecorder API
function initMicRecorder() {
  const startBtn = document.getElementById('btn-start-record');
  const stopBtn = document.getElementById('btn-stop-record');

  if (startBtn) {
    startBtn.addEventListener('click', startRecording);
  }
  if (stopBtn) {
    stopBtn.addEventListener('click', stopRecording);
  }
}

async function startRecording() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    alert('Live audio recording is not supported in this browser or requires an HTTPS/localhost context.');
    return;
  }

  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordedChunks = [];

    let options = {};
    if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
      options = { mimeType: 'audio/webm;codecs=opus' };
    } else if (MediaRecorder.isTypeSupported('audio/webm')) {
      options = { mimeType: 'audio/webm' };
    }

    mediaRecorder = new MediaRecorder(mediaStream, options);

    mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) {
        recordedChunks.push(e.data);
      }
    };

    mediaRecorder.onstop = () => {
      // Release hardware tracks
      if (mediaStream) {
        mediaStream.getTracks().forEach(track => track.stop());
        mediaStream = null;
      }

      const mimeType = mediaRecorder.mimeType || 'audio/webm';
      const blob = new Blob(recordedChunks, { type: mimeType });

      const reader = new FileReader();
      reader.onloadend = () => {
        recordedAudioBase64 = reader.result;
        const hint = document.getElementById('mic-status-hint');
        if (hint) {
          hint.textContent = `✓ Recording ready (${formatTime(recordSeconds)}). Click 'Process & Ingest Meeting' below.`;
          hint.style.color = '#34d399';
        }
      };
      reader.readAsDataURL(blob);

      // Reset visualizer & timer
      const visualizer = document.getElementById('mic-visualizer');
      if (visualizer) visualizer.classList.remove('recording');
      clearInterval(recordTimerInterval);
    };

    mediaRecorder.start(250);

    // Update UI
    const startBtn = document.getElementById('btn-start-record');
    const stopBtn = document.getElementById('btn-stop-record');
    if (startBtn) startBtn.disabled = true;
    if (stopBtn) stopBtn.disabled = false;

    const visualizer = document.getElementById('mic-visualizer');
    if (visualizer) visualizer.classList.add('recording');

    const timer = document.getElementById('record-timer');
    recordSeconds = 0;
    if (timer) timer.textContent = '00:00';

    const hint = document.getElementById('mic-status-hint');
    if (hint) {
      hint.textContent = 'Recording live... Speak clearly into your microphone.';
      hint.style.color = '#f43f5e';
    }

    recordTimerInterval = setInterval(() => {
      recordSeconds++;
      if (timer) timer.textContent = formatTime(recordSeconds);
    }, 1000);

    // Prepopulate session title
    const titleInput = document.getElementById('ingest-session-title');
    if (titleInput && (!titleInput.value || titleInput.value === 'Executive Strategy Sync')) {
      const now = new Date();
      titleInput.value = `Live Voice Meeting ${now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
    }
  } catch (err) {
    console.error('Microphone access failed:', err);
    alert(`Could not access microphone: ${err.message || err}`);
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop();
  }

  const startBtn = document.getElementById('btn-start-record');
  const stopBtn = document.getElementById('btn-stop-record');
  if (startBtn) {
    startBtn.disabled = false;
    startBtn.innerHTML = '<span class="record-dot"></span> Record Again';
  }
  if (stopBtn) {
    stopBtn.disabled = true;
  }
}

function formatTime(totalSeconds) {
  const mins = Math.floor(totalSeconds / 60).toString().padStart(2, '0');
  const secs = (totalSeconds % 60).toString().padStart(2, '0');
  return `${mins}:${secs}`;
}

// Fetch System Status
async function loadSystemStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    const badge = document.getElementById('provider-badge');
    if (badge) {
      badge.textContent = `${data.mode.toUpperCase()} MODE | ${data.sessions_count} Sessions`;
    }
  } catch (err) {
    console.error('Failed to load status:', err);
  }
}

// Fetch Sessions List
async function loadSessions() {
  const container = document.getElementById('sessions-list-container');
  try {
    const res = await fetch('/api/sessions');
    const data = await res.json();
    const countBadge = document.getElementById('sessions-count-badge');
    if (countBadge) countBadge.textContent = data.sessions.length;

    if (data.sessions.length === 0) {
      container.innerHTML = '<div class="empty-state">No sessions found in database. Ingest an audio file to begin.</div>';
      return;
    }

    container.innerHTML = '';
    data.sessions.forEach((s, idx) => {
      const card = document.createElement('div');
      const isCardActive = currentSessionId ? s.session_id === currentSessionId : idx === 0;
      card.className = `session-card ${isCardActive ? 'active' : ''}`;
      card.setAttribute('data-id', s.session_id);
      card.innerHTML = `
        <div class="session-card-title">${escapeHtml(s.title || s.session_id)}</div>
        <div class="session-card-meta">
          <span>${s.turn_count || 0} turns</span> &bull; 
          <span>${s.fact_count || 0} facts</span> &bull; 
          <span>${s.task_count || 0} tasks</span>
        </div>
      `;
      card.addEventListener('click', () => {
        document.querySelectorAll('.session-card').forEach(c => c.classList.remove('active'));
        card.classList.add('active');
        loadSessionDetails(s.session_id);
      });
      container.appendChild(card);
    });

    if (!currentSessionId && data.sessions.length > 0) {
      loadSessionDetails(data.sessions[0].session_id);
    }
  } catch (err) {
    container.innerHTML = '<div class="empty-state">Error loading sessions.</div>';
    console.error(err);
  }
}

// Load Full Session Details
async function loadSessionDetails(sessionId) {
  currentSessionId = sessionId;
  try {
    const res = await fetch(`/api/sessions/${sessionId}`);
    const data = await res.json();

    // Update Hero Banner
    document.getElementById('hero-session-id').textContent = data.session_id;
    document.getElementById('hero-session-title').textContent = data.title || data.session_id;
    document.getElementById('hero-recorded-date').textContent = `Recorded: ${data.recorded_at ? data.recorded_at.split('T')[0] : 'Recent'}`;
    document.getElementById('hero-turn-count').textContent = `${data.transcript.length} Turns`;
    const speakers = [...new Set(data.transcript.map(t => t.speaker_name))].join(', ');
    document.getElementById('hero-participants').textContent = `Speakers: ${speakers || 'Unknown'}`;

    // Render Transcript
    const transcriptContainer = document.getElementById('transcript-stream-container');
    if (data.transcript.length === 0) {
      transcriptContainer.innerHTML = '<div class="empty-state">No transcript turns found.</div>';
    } else {
      transcriptContainer.innerHTML = data.transcript.map(turn => `
        <div class="turn-card">
          <div class="turn-avatar">${turn.speaker_name ? turn.speaker_name[0].toUpperCase() : 'S'}</div>
          <div class="turn-content">
            <div class="turn-header">
              <span class="turn-speaker-name">${escapeHtml(turn.speaker_name)}</span>
              <span class="turn-timestamp">[${turn.start_ts.toFixed(1)}s - ${turn.end_ts.toFixed(1)}s]</span>
            </div>
            <p class="turn-text">${escapeHtml(turn.text)}</p>
          </div>
        </div>
      `).join('');
    }

    // Render Decisions
    const decisionsContainer = document.getElementById('decisions-cards-container');
    document.getElementById('decisions-count-badge').textContent = data.decisions.length;
    if (data.decisions.length === 0) {
      decisionsContainer.innerHTML = '<div class="empty-state">No decisions extracted.</div>';
    } else {
      decisionsContainer.innerHTML = data.decisions.map(d => `
        <div class="item-card">
          <div class="item-card-title">${escapeHtml(d.decision)}</div>
          <div class="item-card-meta">Agreed by: ${escapeHtml(d.agreed_by.join(', ') || 'Team')}</div>
        </div>
      `).join('');
    }

    // Render Tasks
    const tasksContainer = document.getElementById('tasks-cards-container');
    document.getElementById('tasks-count-badge').textContent = data.action_items.length;
    if (data.action_items.length === 0) {
      tasksContainer.innerHTML = '<div class="empty-state">No action items extracted.</div>';
    } else {
      tasksContainer.innerHTML = data.action_items.map(t => `
        <div class="item-card">
          <div class="item-card-title">${escapeHtml(t.task_description)}</div>
          <div class="item-card-meta">Assignee: <strong>${escapeHtml(t.assignee_name)}</strong> ${t.deadline ? `&bull; Due: ${escapeHtml(t.deadline)}` : ''}</div>
        </div>
      `).join('');
    }

    // Render Facts
    const factsContainer = document.getElementById('facts-cards-container');
    document.getElementById('facts-count-badge').textContent = data.facts.length;
    if (data.facts.length === 0) {
      factsContainer.innerHTML = '<div class="empty-state">No facts extracted.</div>';
    } else {
      factsContainer.innerHTML = data.facts.map(f => `
        <div class="item-card">
          <div class="item-card-title">${escapeHtml(f.statement)}</div>
          <div class="item-card-meta">Verified Statement</div>
        </div>
      `).join('');
    }

    // Render Executive Summary
    if (data.summary) {
      document.getElementById('summary-overview-text').textContent = data.summary.overview || 'No overview available.';
      const hlContainer = document.getElementById('summary-highlights-list');
      if (data.summary.discussion_highlights && data.summary.discussion_highlights.length > 0) {
        hlContainer.innerHTML = data.summary.discussion_highlights.map(h => `<li>${escapeHtml(h)}</li>`).join('');
      } else {
        hlContainer.innerHTML = '<li>No highlights recorded.</li>';
      }
    }
  } catch (err) {
    console.error('Error loading session details:', err);
  }
}

// Generate Sample Audio
async function handleGenerateSample() {
  const btn = document.getElementById('btn-generate-sample');
  const originalText = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = 'Generating Audio...';

  try {
    const res = await fetch('/api/generate-sample', { method: 'POST' });
    const data = await res.json();
    alert(`Generated audio file: ${data.file_path} (${(data.size_bytes / 1024).toFixed(1)} KB)`);
  } catch (err) {
    alert('Failed to generate sample audio.');
    console.error(err);
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalText;
  }
}

// Handle Multi-Source Ingest Form Submission
async function handleIngestForm(e) {
  e.preventDefault();

  const title = document.getElementById('ingest-session-title').value.trim();
  const mode = document.getElementById('ingest-provider-mode').value;
  const submitBtn = document.getElementById('btn-submit-ingest');

  let endpoint = '';
  let payload = {};

  if (activeSourceTab === 'source-upload') {
    if (!uploadedFileData || !uploadedFileData.base64) {
      alert('Please select or drop an audio file first.');
      return;
    }
    endpoint = '/api/upload';
    payload = {
      audio_base64: uploadedFileData.base64,
      filename: uploadedFileData.filename,
      title: title,
      mode: mode,
    };
  } else if (activeSourceTab === 'source-mic') {
    if (!recordedAudioBase64) {
      alert('Please record a voice clip with your microphone before submitting.');
      return;
    }
    endpoint = '/api/upload';
    payload = {
      audio_base64: recordedAudioBase64,
      filename: `mic_recording_${Date.now()}.webm`,
      title: title,
      mode: mode,
    };
  } else if (activeSourceTab === 'source-url') {
    const url = document.getElementById('ingest-url-input').value.trim();
    if (!url) {
      alert('Please enter a valid audio URL.');
      return;
    }
    endpoint = '/api/fetch-audio';
    payload = {
      url: url,
      title: title,
      mode: mode,
    };
  } else if (activeSourceTab === 'source-path') {
    const filePath = document.getElementById('ingest-file-path').value.trim();
    if (!filePath) {
      alert('Please enter an audio file path on the server.');
      return;
    }
    endpoint = '/api/ingest';
    payload = {
      file_path: filePath,
      title: title,
      mode: mode,
    };
  }

  submitBtn.disabled = true;
  submitBtn.textContent = 'Processing Audio Intelligence...';

  try {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (data.error) {
      alert(`Ingestion failed: ${data.error}`);
    } else {
      closeModal();
      resetUploadedFile();
      recordedAudioBase64 = null;

      await loadSessions();
      await loadSystemStatus();

      if (data.session_id) {
        currentSessionId = data.session_id;
        await loadSessionDetails(data.session_id);
      }

      alert(`Session '${title || data.session_id}' ingested successfully!\nTurns: ${data.turns_count || 0} | Facts: ${data.facts_count || 0} | Tasks: ${data.tasks_count || 0}`);
    }
  } catch (err) {
    alert('Failed to ingest session: ' + err.message);
    console.error(err);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = 'Process & Ingest Meeting';
  }
}

// Chat / Ask AI Query
async function handleChatQuery(e) {
  e.preventDefault();
  const input = document.getElementById('chat-query-input');
  const query = input.value.trim();
  if (!query) return;

  const history = document.getElementById('chat-history-container');

  // Render user question
  const userMsg = document.createElement('div');
  userMsg.className = 'chat-message user';
  userMsg.innerHTML = `
    <div class="chat-avatar">ME</div>
    <div class="chat-bubble"><p>${escapeHtml(query)}</p></div>
  `;
  history.appendChild(userMsg);
  input.value = '';
  history.scrollTop = history.scrollHeight;

  // Bot loading placeholder
  const botMsg = document.createElement('div');
  botMsg.className = 'chat-message bot';
  botMsg.innerHTML = `
    <div class="chat-avatar">AI</div>
    <div class="chat-bubble"><p>Searching conversation records...</p></div>
  `;
  history.appendChild(botMsg);
  history.scrollTop = history.scrollHeight;

  try {
    const res = await fetch('/api/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: query, session_id: currentSessionId }),
    });
    const data = await res.json();

    let citationsHtml = '';
    if (data.citations && data.citations.length > 0) {
      citationsHtml = data.citations.map(c => `
        <div class="citation-chip">
          <strong>${escapeHtml(c.speaker_name)}</strong> [${escapeHtml(c.timestamp_str)}]: "${escapeHtml(c.verbatim_quote)}"
        </div>
      `).join('');
    }

    botMsg.querySelector('.chat-bubble').innerHTML = `
      <p>${escapeHtml(data.answer_text)}</p>
      ${citationsHtml}
    `;
    history.scrollTop = history.scrollHeight;
  } catch (err) {
    botMsg.querySelector('.chat-bubble').innerHTML = '<p>Error retrieving answer from memory.</p>';
    console.error(err);
  }
}

// Search sessions in sidebar
function handleSessionSearch(e) {
  const filter = e.target.value.toLowerCase();
  document.querySelectorAll('.session-card').forEach(card => {
    const title = card.querySelector('.session-card-title').textContent.toLowerCase();
    card.style.display = title.includes(filter) ? 'block' : 'none';
  });
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
