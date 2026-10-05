(() => {
  const stepCards = [...document.querySelectorAll('.pipeline-step')];
  const pipelineMap = document.getElementById('pipeline-map');
  const signalBead = document.getElementById('signal-bead');
  const playButton = document.getElementById('play-pipeline');
  const replayButton = document.getElementById('replay-pipeline');
  const playLabel = document.getElementById('play-label');
  const modeButtons = [...document.querySelectorAll('.mini-control')];
  const glossaryDetail = document.getElementById('glossary-detail');

  let activeStep = 0;
  let playbackTimer = null;

  const glossary = {
    waveform: 'A waveform is the shape of the microphone signal across time. The height is related to pressure/energy; the horizontal position is time.',
    vad: 'Voice Activity Detection (VAD) marks regions that probably contain speech. It is a boundary finder, not a speech-to-text model.',
    diarization: 'Diarization answers “which voice is speaking when?” When there is no reliable name, this project keeps the label anonymous instead of inventing an identity.',
    provenance: 'Provenance records where a result came from: a Meet transcript, acoustic diarization, speaker matching, or an unknown source.',
  };

  function setActiveStep(stepNumber) {
    activeStep = stepNumber;
    stepCards.forEach((card) => card.classList.toggle('active', Number(card.dataset.step) === stepNumber));
    if (!signalBead || !pipelineMap || !stepNumber) return;
    const card = stepCards.find((item) => Number(item.dataset.step) === stepNumber);
    if (!card) return;
    const mapBox = pipelineMap.getBoundingClientRect();
    const cardBox = card.getBoundingClientRect();
    const top = cardBox.top - mapBox.top + Math.min(cardBox.height * .38, 72);
    signalBead.style.top = `${top}px`;
    signalBead.style.borderColor = stepNumber === 8 ? 'var(--dsp-orange)' : 'var(--dsp-mint)';
    signalBead.style.boxShadow = `0 0 18px ${stepNumber === 8 ? 'var(--dsp-orange)' : 'var(--dsp-mint)'}`;
  }

  function stopPlayback() {
    if (playbackTimer) window.clearInterval(playbackTimer);
    playbackTimer = null;
    if (playButton) playButton.classList.remove('is-playing');
    if (playLabel) playLabel.textContent = 'Play the pipeline';
  }

  function playPipeline() {
    stopPlayback();
    let next = 1;
    setActiveStep(next);
    if (playButton) playButton.classList.add('is-playing');
    if (playLabel) playLabel.textContent = 'Pipeline is moving…';
    playbackTimer = window.setInterval(() => {
      next += 1;
      if (next > stepCards.length) {
        stopPlayback();
        return;
      }
      setActiveStep(next);
    }, 1250);
  }

  stepCards.forEach((card) => {
    const activate = () => { stopPlayback(); setActiveStep(Number(card.dataset.step)); };
    card.addEventListener('click', activate);
    card.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); activate(); }
    });
  });

  playButton?.addEventListener('click', () => {
    if (playbackTimer) stopPlayback(); else playPipeline();
  });
  replayButton?.addEventListener('click', () => {
    document.getElementById('pipeline')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    window.setTimeout(playPipeline, 500);
  });

  modeButtons.forEach((button) => {
    button.addEventListener('click', () => {
      modeButtons.forEach((item) => item.classList.remove('active'));
      button.classList.add('active');
      pipelineMap?.classList.toggle('technical', button.dataset.mode === 'technical');
    });
  });

  document.querySelectorAll('.glossary-card').forEach((card) => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.glossary-card').forEach((item) => item.classList.remove('active'));
      card.classList.add('active');
      if (glossaryDetail) glossaryDetail.textContent = glossary[card.dataset.term] || 'This term is part of the DSP vocabulary.';
    });
  });

  const resizeObserver = new ResizeObserver(() => {
    if (activeStep) setActiveStep(activeStep);
  });
  if (pipelineMap && 'ResizeObserver' in window) resizeObserver.observe(pipelineMap);
  window.addEventListener('resize', () => { if (activeStep) setActiveStep(activeStep); });
  setActiveStep(1);
})();
