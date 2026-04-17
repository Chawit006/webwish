/* ─────────────────────────────────────────
   xGrounded · main.js
   ───────────────────────────────────────── */

let selectedPlanId = null;
let selectedProductName = '';

// ─── COUNTER ANIMATION ──────────────────────
(function () {
  const el = document.getElementById('sold-count');
  if (!el) return;
  const target = parseInt(el.dataset.target || '1247', 10);
  let cur = 0;
  const timer = setInterval(() => {
    cur += Math.ceil((target - cur) / 10);
    if (cur >= target) { cur = target; clearInterval(timer); }
    el.textContent = cur.toLocaleString();
  }, 40);
})();

// ─── TICKER ─────────────────────────────────
(function () {
  const t = document.getElementById('ticker');
  if (!t) return;
  const items = [
    'Netflix Premium', 'Disney+ Hotstar', 'Discord Nitro', 'YouTube Premium',
    'Spotify Premium', 'Prime Video', 'Netflix 4K', 'Disney+ Family'
  ];
  const html = [...items, ...items]
    .map(i => `<span class="ticker-item"><span>●</span>${i}</span>`)
    .join('');
  t.innerHTML = html + html;
})();

// ─── TOAST NOTIFICATIONS ────────────────────
(function () {
  const wrap = document.getElementById('toastWrap');
  if (!wrap) return;

  const toasts = [
    { name: 'ต้าว',   msg: 'สั่งซื้อ Netflix Premium',  time: 'เมื่อกี้' },
    { name: 'มิ้ว',   msg: 'สั่งซื้อ Discord Nitro',    time: '2 นาทีที่แล้ว' },
    { name: 'เอิร์ธ', msg: 'สั่งซื้อ Disney+ Hotstar',  time: '5 นาทีที่แล้ว' },
    { name: 'แบม',    msg: 'สั่งซื้อ YouTube Premium',  time: 'เมื่อกี้' },
    { name: 'ไทร์',   msg: 'สั่งซื้อ Spotify Premium',  time: '3 นาทีที่แล้ว' },
  ];
  let ti = 0;

  function showToast() {
    const d = toasts[ti % toasts.length]; ti++;
    const el = document.createElement('div');
    el.className = 'toast';
    el.innerHTML = `
      <div class="toast-avatar">${d.name[0]}</div>
      <div class="toast-info">
        <div class="toast-name">${d.name}</div>
        <div class="toast-msg">${d.msg}</div>
      </div>
      <div class="toast-time">${d.time}</div>
    `;
    wrap.appendChild(el);
    setTimeout(() => el.classList.add('hide'), 3000);
    setTimeout(() => el.remove(), 3500);
  }

  setTimeout(() => { showToast(); setInterval(showToast, 5000); }, 2000);
})();

// ─── FAQ ACCORDION ───────────────────────────
document.querySelectorAll('.faq-q').forEach(btn => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.faq-item');
    const wasOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach(i => i.classList.remove('open'));
    if (!wasOpen) item.classList.add('open');
  });
});

// ─── PRODUCT CARD CLICK ──────────────────────
document.querySelectorAll('.product-card').forEach(card => {
  card.addEventListener('click', () => {
    const id   = parseInt(card.dataset.productId, 10);
    const name = card.dataset.productName;
    openModal(id, name);
  });
});

// ─── MODAL ───────────────────────────────────
function openModal(productId, productName) {
  selectedProductName = productName;

  fetch('/api/products')
    .then(r => r.json())
    .then(data => {
      const prod = data.find(p => p.id === productId);
      if (!prod) return;

      document.getElementById('modalTitle').textContent = productName + ' — เลือกแพ็กเกจ';
      const container = document.getElementById('modalPlans');
      container.innerHTML = prod.plans.map((pl, i) => `
        <div class="modal-plan ${i === 0 ? 'active' : ''}"
             data-plan-id="${pl.id}"
             data-price="${pl.price}">
          <div>
            <div class="plan-name">${pl.name}</div>
            <div class="plan-detail">${pl.detail || ''}</div>
          </div>
          <div class="plan-price">฿${pl.price}</div>
        </div>
      `).join('');

      // bind click on each plan
      container.querySelectorAll('.modal-plan').forEach(el => {
        el.addEventListener('click', () => selectPlan(el));
      });

      if (prod.plans.length > 0) {
        selectedPlanId = prod.plans[0].id;
      }

      document.getElementById('modalOverlay').classList.add('show');
    });
}

function selectPlan(el) {
  document.querySelectorAll('.modal-plan').forEach(p => p.classList.remove('active'));
  el.classList.add('active');
  selectedPlanId = parseInt(el.dataset.planId, 10);
}

function closeModalBtn() {
  document.getElementById('modalOverlay').classList.remove('show');
}

// click backdrop → close
document.getElementById('modalOverlay')?.addEventListener('click', (e) => {
  if (e.target === document.getElementById('modalOverlay')) closeModalBtn();
});
// close button
document.getElementById('modalCloseBtn')?.addEventListener('click', closeModalBtn);

// ─── SUBMIT ORDER ────────────────────────────
document.getElementById('submitOrderBtn')?.addEventListener('click', () => {
  if (!selectedPlanId) return;
  const name = document.getElementById('buyerName').value.trim() || 'ผู้ซื้อ';
  const line = document.getElementById('buyerLine').value.trim() || '';

  const planEl = document.querySelector('.modal-plan.active');
  const amount = planEl ? parseFloat(planEl.dataset.price) : 0;

  fetch('/api/orders', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      plan_id: selectedPlanId,
      buyer_name: name,
      buyer_line: line,
      amount: amount,
    })
  })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        alert('✅ สั่งซื้อสำเร็จ! ทีมงานจะแจ้งข้อมูลบัญชีให้ทาง Line ครับ');
        closeModalBtn();
      }
    })
    .catch(() => alert('เกิดข้อผิดพลาด กรุณาลองใหม่'));
});