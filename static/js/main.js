(function () {
    function getCookie(name) {
      const value = `; ${document.cookie}`;
      const parts = value.split(`; ${name}=`);
      if (parts.length === 2) return parts.pop().split(';').shift();
      return '';
    }
  
    const csrfToken = getCookie('csrftoken');
  
    let toastTimer;
    function showToast(message, isError) {
      const toast = document.getElementById('toast');
      if (!toast) return;
      toast.textContent = message;
      toast.className = 'toast show' + (isError ? ' error' : '');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(function () { toast.className = 'toast'; }, 3000);
    }
  
    document.querySelectorAll('.add-to-cart').forEach(function (btn) {
      btn.addEventListener('click', async function () {
        const id = btn.dataset.productId;
        const input = document.getElementById('qty-' + id);
        let quantity = input ? parseInt(input.value, 10) : 1;
        if (isNaN(quantity) || quantity < 1) quantity = 1;
  
        btn.disabled = true;
        try {
          const response = await fetch(btn.dataset.addUrl, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({ product_id: id, quantity: quantity }),
          });
          const data = await response.json();
          if (data.ok) {
            const badge = document.getElementById('cart-badge');
            if (badge) badge.textContent = data.cart_count;
            showToast(data.message);
          } else {
            showToast(data.message || 'Could not add this item.', true);
          }
        } catch (error) {
          showToast('Network error. Please try again.', true);
        } finally {
          btn.disabled = false;
        }
      });
    });
  
    document.querySelectorAll('.qty-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const form = btn.closest('.qty-form');
        const input = form.querySelector('.qty-input');
        const step = parseInt(btn.dataset.step, 10);
        const min = parseInt(input.min || '0', 10);
        const max = parseInt(input.max || '999', 10);
        const next = parseInt(input.value || '0', 10) + step;
        input.value = Math.min(max, Math.max(min, next));
      });
    });
  
    const phone = document.querySelector('input[name="phone"]');
    if (phone) {
      phone.addEventListener('blur', function () {
        const digits = (phone.value.match(/\d/g) || []).length;
        phone.classList.toggle('invalid', digits > 0 && digits < 7);
      });
    }
  
    const search = document.querySelector('.search-bar input[type="search"]');
    if (search) {
      search.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') search.value = '';
      });
    }
  })();
  