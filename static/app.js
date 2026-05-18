// DOM 元素
const textarea = document.getElementById('prompt');
const generateBtn = document.getElementById('generate');
const spinner = document.getElementById('spinner');
const chartDiv = document.getElementById('chart');
const toast = document.getElementById('toast');
const quickBtns = document.querySelectorAll('.quick-btn');

// 快捷示例点击 → 填入 textarea
quickBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    textarea.value = btn.dataset.prompt;
  });
});

// 生成图表
async function generate() {
  const prompt = textarea.value.trim();
  if (!prompt) return;

  // 显示 loading
  spinner.classList.add('active');
  generateBtn.disabled = true;
  hideToast();

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt, chart_type: 'math_3d' })
    });
    const data = await res.json();

    if (data.success) {
      const fig = JSON.parse(data.figure_json);
      Plotly.newPlot('chart', fig.data, fig.layout, {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['lasso2d', 'select2d']
      });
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

// Toast
function showToast(msg) {
  toast.textContent = msg;
  toast.classList.add('active');
  setTimeout(() => toast.classList.remove('active'), 4000);
}
function hideToast() { toast.classList.remove('active'); }

// 事件绑定
generateBtn.addEventListener('click', generate);
document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.key === 'Enter') generate();
});
