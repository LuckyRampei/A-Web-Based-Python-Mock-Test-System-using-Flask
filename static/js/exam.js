// Live countdown. Initial value is computed server-side (data-remaining) so a
// page refresh never resets the clock - we just continue counting locally.
(function () {
  const timerEl = document.getElementById("timer");
  if (!timerEl) return;

  let remaining = parseInt(timerEl.dataset.remaining, 10) || 0;

  function pad(n) { return String(n).padStart(2, "0"); }

  function render() {
    const h = Math.floor(remaining / 3600);
    const m = Math.floor((remaining % 3600) / 60);
    const s = remaining % 60;
    timerEl.textContent = (h > 0 ? pad(h) + ":" : "") + pad(m) + ":" + pad(s);
  }

  render();
  const interval = setInterval(() => {
    remaining -= 1;
    if (remaining <= 0) {
      remaining = 0;
      render();
      clearInterval(interval);
      document.getElementById("submitForm").submit();  // auto-submit on timeout
      return;
    }
    render();
  }, 1000);
})();

// Sets the action the shared exam form performs before submitting.
function setAction(action) {
  document.getElementById("actionField").value = action;
}

function confirmFinish() {
  if (confirm("Finish the exam now? You won't be able to change answers after this.")) {
    document.getElementById("submitForm").submit();
  }
}
