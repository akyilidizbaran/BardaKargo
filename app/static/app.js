document.addEventListener('DOMContentLoaded', function () {

    // --- Helper: Copy to Clipboard ---
    window.copyToClipboard = function (text) {
        navigator.clipboard.writeText(text).then(() => {
            showToast('Kopyalandı: ' + text, 'success');
        });
    };

    // --- Helper: Toast ---
    function showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container');
        if (!toastContainer) return;

        const bgClass = type === 'success' ? 'bg-success' : (type === 'danger' ? 'bg-danger' : 'bg-primary');
        const toastEl = document.createElement('div');
        toastEl.className = `toast align-items-center text-white ${bgClass} border-0 show`;
        toastEl.setAttribute('role', 'alert');
        toastEl.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        toastContainer.appendChild(toastEl);

        setTimeout(() => toastEl.remove(), 3000);
    }

    // --- Dashboard Logic ---
    const ctxDonut = document.getElementById('statusChart');
    const ctxLine = document.getElementById('trendChart');

    if (ctxDonut || ctxLine) {
        fetch('/api/dashboard')
            .then(res => res.json())
            .then(data => {
                // Status Donut
                if (ctxDonut) {
                    // Translate labels using global STATUS_TR if available
                    const rawLabels = Object.keys(data.status_counts);
                    const labels = (typeof STATUS_TR !== 'undefined')
                        ? rawLabels.map(k => STATUS_TR[k] || k)
                        : rawLabels;

                    new Chart(ctxDonut, {
                        type: 'doughnut',
                        data: {
                            labels: labels,
                            datasets: [{
                                data: Object.values(data.status_counts),
                                backgroundColor: ['#6c757d', '#0dcaf0', '#ffc107', '#0d6efd', '#6f42c1', '#198754', '#dc3545'],
                            }]
                        },
                        options: { maintainAspectRatio: false }
                    });
                }

                // Trend Line
                if (ctxLine) {
                    new Chart(ctxLine, {
                        type: 'line',
                        data: {
                            labels: data.daily_counts.map(d => d.date),
                            datasets: [{
                                label: 'Günlük Gönderi',
                                data: data.daily_counts.map(d => d.count),
                                borderColor: '#0d6efd',
                                tension: 0.3,
                                fill: true,
                                backgroundColor: 'rgba(13, 110, 253, 0.1)'
                            }]
                        },
                        options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }
                    });
                }
            });
    }

    // --- Table Search & Pagination (Simple Client Side) ---
    const searchInput = document.getElementById('tableSearch');
    if (searchInput) {
        searchInput.addEventListener('keyup', function () {
            const value = this.value.toLowerCase();
            const rows = document.querySelectorAll('#shipmentTable tbody tr');
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(value) ? '' : 'none';
            });
        });
    }

    // --- New Shipment: Cascading Dropdowns & Modals ---
    const senderSelect = document.querySelector('select[name="sender_id"]');
    const receiverSelect = document.querySelector('select[name="receiver_id"]');
    const senderAddrSelect = document.querySelector('select[name="sender_addr_id"]');
    const receiverAddrSelect = document.querySelector('select[name="receiver_addr_id"]');

    function loadAddresses(custId, targetSelect) {
        targetSelect.innerHTML = '<option value="">Yükleniyor...</option>';

        let url = custId ? `/api/customers/${custId}/addresses` : `/api/addresses`;

        fetch(url)
            .then(res => res.json())
            .then(data => {
                targetSelect.innerHTML = '<option value="">Seçiniz...</option>';
                data.forEach(addr => {
                    let label = addr.label || 'Adres';
                    let owner = addr.customer_name ? ` (${addr.customer_name})` : '';
                    targetSelect.innerHTML += `<option value="${addr.id}">${addr.city} - ${label}${owner}</option>`;
                });
            });
    }

    if (senderSelect) {
        // Load all initially
        loadAddresses('', senderAddrSelect);

        senderSelect.addEventListener('change', e => {
            loadAddresses(e.target.value, senderAddrSelect);
        });
    }
    if (receiverSelect) {
        // Load all initially
        loadAddresses('', receiverAddrSelect);

        receiverSelect.addEventListener('change', e => {
            loadAddresses(e.target.value, receiverAddrSelect);
        });
    }

    // Handle New Customer Modal
    const btnSaveCustomer = document.getElementById('btnSaveCustomer');
    if (btnSaveCustomer) {
        btnSaveCustomer.addEventListener('click', () => {
            const name = document.getElementById('newCustName').value;
            const phone = document.getElementById('newCustPhone').value;
            const email = document.getElementById('newCustEmail').value;

            if (!name) return alert("İsim zorunlu");

            fetch('/api/customers', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ full_name: name, phone, email })
            }).then(res => res.json()).then(data => {
                if (data.id) {
                    showToast('Müşteri eklendi', 'success');
                    // Add to both dropdowns
                    const opt = `<option value="${data.id}">${data.full_name}</option>`;
                    if (senderSelect) senderSelect.innerHTML += opt;
                    if (receiverSelect) receiverSelect.innerHTML += opt;

                    // Close modal
                    var modalEl = document.getElementById('addCustomerModal');
                    var modal = bootstrap.Modal.getInstance(modalEl);
                    modal.hide();

                    // Clear form
                    document.getElementById('newCustName').value = '';
                } else {
                    alert(data.error);
                }
            });
        });
    }

    // Handle New Address Modal
    const btnSaveAddress = document.getElementById('btnSaveAddress');
    if (btnSaveAddress) {
        btnSaveAddress.addEventListener('click', () => {
            // Determine which customer is "active" for this address default
            // Simplified: User must ensure they pick correct customer in modal if we make it generic, 
            // but let's assume we want to add to the Sender or Receiver based on context.
            // For simplicity, let's just use a select inside the modal or pass context.
            // UI Challenge: Where did they click "Add Address"? Sender or Receiver side?

            // Quick fix: Add Customer Select inside Address Modal
            const custId = document.getElementById('newAddrCustId').value;
            const city = document.getElementById('newAddrCity').value;
            const label = document.getElementById('newAddrLabel').value;
            const full = document.getElementById('newAddrFull').value;

            if (!custId || !city) return alert("Müşteri ve Şehir zorunlu");

            fetch('/api/addresses', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ customer_id: custId, city, label, full_address: full })
            }).then(res => res.json()).then(data => {
                if (data.id) {
                    showToast('Adres eklendi', 'success');
                    // If this customer is currently selected in sender or receiver, refresh that list
                    if (senderSelect && senderSelect.value == custId) loadAddresses(custId, senderAddrSelect);
                    if (receiverSelect && receiverSelect.value == custId) loadAddresses(custId, receiverAddrSelect);

                    var modal = bootstrap.Modal.getInstance(document.getElementById('addAddressModal'));
                    modal.hide();
                }
            });
        });
    }
});
