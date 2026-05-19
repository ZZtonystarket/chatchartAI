// ============================================================
// DOM 元素
// ============================================================
const sidebarItems = document.querySelectorAll('.sidebar-item');
const panels = document.querySelectorAll('.panel');
const chartPanel = document.getElementById('chart-panel');
const promptInput = document.getElementById('prompt');
const chartTypeSelect = document.getElementById('chart-type');
const generateBtn = document.getElementById('generate');
const spinner = document.getElementById('spinner');
const chartDiv = document.getElementById('chart');
const toast = document.getElementById('toast');
const animControls = document.getElementById('anim-controls');
const animPlay = document.getElementById('anim-play');
const animPrev = document.getElementById('anim-prev');
const animNext = document.getElementById('anim-next');
const animProgress = document.getElementById('anim-progress');
const animCounter = document.getElementById('anim-counter');
const animSpeed = document.getElementById('anim-speed');

// ============================================================
// 面板切换
// ============================================================
sidebarItems.forEach(item => {
  item.addEventListener('click', () => {
    const target = item.dataset.panel;
    sidebarItems.forEach(i => i.classList.remove('active'));
    item.classList.add('active');
    panels.forEach(p => p.classList.remove('active'));
    document.getElementById(target).classList.add('active');
  });
});

// ============================================================
// 参考文档示例按钮 → 切换到图表面板 + 填入 prompt
// ============================================================
document.querySelectorAll('.doc-example-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    switchPanel('chart-panel');
    promptInput.value = btn.dataset.prompt;
    promptInput.focus();
  });
});

function switchPanel(targetId) {
  sidebarItems.forEach(i => {
    i.classList.toggle('active', i.dataset.panel === targetId);
  });
  panels.forEach(p => p.classList.remove('active'));
  document.getElementById(targetId).classList.add('active');
}

// ============================================================
// 快捷示例按钮
// ============================================================
document.querySelectorAll('.quick-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    promptInput.value = btn.dataset.prompt;
  });
});

// ============================================================
// 生成图表
// ============================================================
async function generate() {
  const prompt = promptInput.value.trim();
  if (!prompt) return;

  spinner.classList.add('active');
  generateBtn.disabled = true;
  hideToast();
  hideAnimControls();

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt, chart_type: chartTypeSelect.value })
    });
    const data = await res.json();

    if (data.success) {
      const fig = JSON.parse(data.figure_json);
      Plotly.newPlot('chart', fig.data, fig.layout, {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['lasso2d', 'select2d']
      });

      // 检测是否有动画帧
      if (fig.frames && fig.frames.length > 0) {
        initAnimation(fig);
      }

      chartDiv.scrollIntoView({ behavior: 'smooth' });
    } else {
      showToast(data.error || '生成失败');
    }
  } catch (err) {
    showToast('网络错误: ' + err.message);
  } finally {
    spinner.classList.remove('active');
    generateBtn.disabled = false;
  }
}

// ============================================================
// 动画控制
// ============================================================
let animState = null;

function initAnimation(fig) {
  animState = {
    playing: false,
    currentFrame: 0,
    totalFrames: fig.frames.length,
    speed: parseFloat(animSpeed.value),
    frameDuration: 100
  };

  animControls.style.display = 'flex';
  animCounter.textContent = `1 / ${animState.totalFrames}`;
  animProgress.max = animState.totalFrames - 1;
  animProgress.value = 0;
  animPlay.textContent = '▶';

  // 绑定 Plotly 动画事件监听帧变化
  chartDiv.removeAllListeners?.('plotly_animatingframe');
  chartDiv.on('plotly_animatingframe', function(evt) {
    animState.currentFrame = parseInt(evt.frame.name.replace('frame_', '')) || 0;
    animProgress.value = animState.currentFrame;
    animCounter.textContent = `${animState.currentFrame + 1} / ${animState.totalFrames}`;
  });

  chartDiv.removeAllListeners?.('plotly_animated');
  chartDiv.on('plotly_animated', function() {
    if (animState.currentFrame >= animState.totalFrames - 1) {
      animState.playing = false;
      animPlay.textContent = '▶';
    }
  });
}

function togglePlay() {
  if (!animState) return;
  if (animState.playing) {
    pauseAnim();
  } else {
    playAnim();
  }
}

function playAnim() {
  animState.playing = true;
  animPlay.textContent = '⏸';
  const dur = animState.frameDuration / animState.speed;
  Plotly.animate('chart', null, {
    transition: { duration: Math.round(dur * 0.3), easing: 'linear' },
    frame: { duration: Math.round(dur), redraw: false },
    mode: 'afterall'
  });
}

function pauseAnim() {
  animState.playing = false;
  animPlay.textContent = '▶';
  Plotly.animate('chart', null, {
    mode: 'immediate',
    transition: { duration: 0 },
    frame: { duration: 0, redraw: false }
  });
}

function stepFrame(delta) {
  if (!animState) return;
  const wasPlaying = animState.playing;
  if (wasPlaying) pauseAnim();
  const next = Math.max(0, Math.min(animState.totalFrames - 1, animState.currentFrame + delta));
  Plotly.animate('chart', [`frame_${next}`], {
    transition: { duration: 0 },
    frame: { duration: 0, redraw: false },
    mode: 'immediate'
  });
  animState.currentFrame = next;
  animProgress.value = next;
  animCounter.textContent = `${next + 1} / ${animState.totalFrames}`;
}

function hideAnimControls() {
  animControls.style.display = 'none';
  animState = null;
}

// 事件绑定
animPlay.addEventListener('click', togglePlay);
animPrev.addEventListener('click', () => stepFrame(-1));
animNext.addEventListener('click', () => stepFrame(1));
animProgress.addEventListener('input', () => {
  if (!animState) return;
  const target = parseInt(animProgress.value);
  Plotly.animate('chart', [`frame_${target}`], {
    transition: { duration: 0 },
    frame: { duration: 0, redraw: false },
    mode: 'immediate'
  });
  animState.currentFrame = target;
  animCounter.textContent = `${target + 1} / ${animState.totalFrames}`;
});
animSpeed.addEventListener('change', () => {
  if (animState) {
    animState.speed = parseFloat(animSpeed.value);
    if (animState.playing) {
      pauseAnim();
      playAnim();
    }
  }
});

// ============================================================
// Toast
// ============================================================
function showToast(msg) {
  toast.textContent = msg;
  toast.classList.add('active');
  setTimeout(() => toast.classList.remove('active'), 4000);
}
function hideToast() { toast.classList.remove('active'); }

// ============================================================
// 全局事件
// ============================================================
generateBtn.addEventListener('click', generate);
document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.key === 'Enter') generate();
});
