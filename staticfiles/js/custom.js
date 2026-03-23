// Water Billing Management System - Custom JavaScript

// =================================================================
// GLOBAL HELPER FUNCTIONS (defined early)
// =================================================================

// Function to get CSRF token from cookies
function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Global function to refresh wallet balance
function refreshBalance() {
    console.log('Refreshing balance...');
    
    var csrftoken = getCookie('csrftoken');
    if (!csrftoken) {
        console.warn('CSRF token not found, using fallback');
    }

    $.ajax({
        url: '/api/wallet/balance/',
        method: 'GET',
        headers: {
            'X-CSRFToken': csrftoken,
            'Cache-Control': 'no-cache'
        },
        xhrFields: {
            withCredentials: true
        },
        success: function (data) {
            if (data && data.balance !== undefined) {
                var newBalance = parseFloat(data.balance);
                
                console.log('Balance data received:', data);
                
                // Update all balance displays
                $('.current-balance, #current-balance, .balance-amount, .wallet-balance').each(function () {
                    var $this = $(this);
                    var currentText = $this.text();
                    
                    // Check if it's a balance display element
                    if (currentText.includes('₹') || currentText.includes('Balance') || 
                        $this.hasClass('current-balance') || $this.hasClass('wallet-balance') ||
                        $this.attr('id') === 'current-balance') {
                        
                        // Format balance with proper currency
                        var formattedBalance = '₹' + newBalance.toFixed(2);
                        $this.text(formattedBalance);
                        
                        // Also update any data attributes
                        $this.data('last-balance', newBalance);
                    }
                });
                
                // Update dashboard balance cards
                $('.balance-card .amount').each(function() {
                    var $this = $(this);
                    if ($this.text().match(/^[\d\.]+$/)) {
                        $this.text(newBalance.toFixed(2));
                    }
                });
                
                // Show notification if balance increased
                var oldBalance = parseFloat($('.current-balance').data('last-known-balance') || 0);
                if (newBalance > oldBalance && oldBalance > 0) {
                    WaterBilling.showNotification(
                        'Balance updated! New balance: ₹' + newBalance.toFixed(2),
                        'success'
                    );
                }
                
                // Store last known balance
                $('.current-balance').data('last-known-balance', newBalance);
                
                console.log('Balance refreshed: ₹' + newBalance.toFixed(2));
            } else {
                console.warn('Invalid balance data received:', data);
            }
        },
        error: function(xhr, status, error) {
            console.error('Error fetching balance:', error, 'Status:', xhr.status);
            
            // Try fallback API endpoint
            if (xhr.status === 404) {
                console.log('Trying fallback balance endpoint...');
                $.ajax({
                    url: '/api/wallet/balance',
                    method: 'GET',
                    success: function(fallbackData) {
                        if (fallbackData && fallbackData.balance !== undefined) {
                            $('.current-balance, #current-balance').text('₹' + parseFloat(fallbackData.balance).toFixed(2));
                        }
                    }
                });
            }
        }
    });
}

$(document).ready(function () {

    // Initialize tooltips
    $('[data-toggle="tooltip"]').tooltip();

    // Initialize popovers
    $('[data-toggle="popover"]').popover();

    // Auto-hide alerts after 5 seconds
    setTimeout(function () {
        $('.alert').fadeOut('slow');
    }, 5000);

    // Confirm delete actions
    $('.btn-danger[href*="delete"]').click(function (e) {
        if (!confirm('Are you sure you want to delete this item? This action cannot be undone.')) {
            e.preventDefault();
        }
    });

    // Form validation enhancements
    $('form').submit(function () {
        var submitBtn = $(this).find('button[type="submit"]');
        submitBtn.prop('disabled', true);
        submitBtn.html('<span class="loading"></span> Processing...');

        // Re-enable after 3 seconds to prevent permanent disable
        setTimeout(function () {
            submitBtn.prop('disabled', false);
            submitBtn.html(submitBtn.data('original-text') || 'Submit');
        }, 3000);
    });

    // Store original button text
    $('button[type="submit"]').each(function () {
        $(this).data('original-text', $(this).html());
    });

    // Number formatting for currency inputs
    $('input[type="number"]').on('blur', function () {
        var value = parseFloat($(this).val());
        if (!isNaN(value)) {
            $(this).val(value.toFixed(2));
        }
    });

    // Auto-calculate consumption in billing forms
    $('#id_previous_reading, #id_current_reading').on('input', function () {
        calculateConsumption();
    });

    function calculateConsumption() {
        var previousReading = parseFloat($('#id_previous_reading').val()) || 0;
        var currentReading = parseFloat($('#id_current_reading').val()) || 0;

        if (currentReading >= previousReading) {
            var consumption = currentReading - previousReading;

            // Display consumption if there's a display element
            if ($('#consumption-display').length) {
                $('#consumption-display').text(consumption.toFixed(2) + ' m³');
            }

            // Calculate estimated amount if rate is available
            var rate = parseFloat($('#rate-per-cubic-meter').text()) || 0;
            if (rate > 0) {
                var estimatedAmount = consumption * rate;
                if ($('#estimated-amount').length) {
                    $('#estimated-amount').text('₹' + estimatedAmount.toFixed(2));
                }
            }
        }
    }

    // Search functionality enhancement
    $('.search-input').on('keyup', function () {
        var searchTerm = $(this).val().toLowerCase();
        var targetTable = $(this).data('target') || 'table tbody tr';

        $(targetTable).each(function () {
            var rowText = $(this).text().toLowerCase();
            if (rowText.indexOf(searchTerm) === -1) {
                $(this).hide();
            } else {
                $(this).show();
            }
        });
    });

    // Print functionality
    $('.print-btn').click(function () {
        window.print();
    });

    // Export to CSV functionality
    $('.export-csv').click(function () {
        var table = $(this).data('table') || 'table';
        exportTableToCSV($(table), 'water_billing_export.csv');
    });

    function exportTableToCSV($table, filename) {
        var $rows = $table.find('tr:has(td)'),
            tmpColDelim = String.fromCharCode(11),
            tmpRowDelim = String.fromCharCode(0),
            colDelim = '","',
            rowDelim = '"\r\n"',
            csv = '"' + $rows.map(function (i, row) {
                var $row = $(row),
                    $cols = $row.find('td');
                return $cols.map(function (j, col) {
                    var $col = $(col),
                        text = $col.text();
                    return text.replace(/"/g, '""');
                }).get().join(tmpColDelim);
            }).get().join(tmpRowDelim)
                .split(tmpRowDelim).join(rowDelim)
                .split(tmpColDelim).join(colDelim) + '"';

        // Add header row
        var $headerRow = $table.find('thead tr:first');
        if ($headerRow.length) {
            var headers = $headerRow.find('th').map(function () {
                return $(this).text();
            }).get().join(colDelim);
            csv = '"' + headers + '"\r\n' + csv;
        }

        downloadCSV(csv, filename);
    }

    function downloadCSV(csv, filename) {
        var csvFile = new Blob([csv], { type: "text/csv" });
        var downloadLink = document.createElement("a");
        downloadLink.download = filename;
        downloadLink.href = window.URL.createObjectURL(csvFile);
        downloadLink.style.display = "none";
        document.body.appendChild(downloadLink);
        downloadLink.click();
        document.body.removeChild(downloadLink);
    }

    // Status badge color updates
    $('.status-select').change(function () {
        var status = $(this).val();
        var badge = $(this).closest('tr').find('.status-badge');

        badge.removeClass('badge-success badge-warning badge-danger');

        switch (status) {
            case 'paid':
                badge.addClass('badge-success').text('Paid');
                break;
            case 'pending':
                badge.addClass('badge-warning').text('Pending');
                break;
            case 'overdue':
                badge.addClass('badge-danger').text('Overdue');
                break;
        }
    });

    // Auto-refresh dashboard data every 5 minutes
    if (window.location.pathname === '/dashboard/') {
        setInterval(function () {
            location.reload();
        }, 300000); // 5 minutes
    }

    // Sidebar menu state persistence
    $('.nav-sidebar .nav-link').click(function () {
        localStorage.setItem('activeMenu', $(this).attr('href'));
    });

    // Restore active menu state
    var activeMenu = localStorage.getItem('activeMenu');
    if (activeMenu) {
        $('.nav-sidebar .nav-link[href="' + activeMenu + '"]').addClass('active');
    }

    // Form field validation
    $('input[required]').on('blur', function () {
        if ($(this).val() === '') {
            $(this).addClass('is-invalid');
        } else {
            $(this).removeClass('is-invalid').addClass('is-valid');
        }
    });

    // Email validation
    $('input[type="email"]').on('blur', function () {
        var email = $(this).val();
        var emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

        if (email && !emailRegex.test(email)) {
            $(this).addClass('is-invalid');
        } else if (email) {
            $(this).removeClass('is-invalid').addClass('is-valid');
        }
    });

    // Phone number formatting
    $('input[type="tel"], input[name*="phone"], input[name*="contact"]').on('input', function () {
        var value = $(this).val().replace(/\D/g, '');
        var formattedValue = value.replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
        $(this).val(formattedValue);
    });

    // Meter number validation
    $('input[name*="meter"]').on('input', function () {
        $(this).val($(this).val().toUpperCase());
    });

    // Client code validation
    $('input[name*="code"]').on('input', function () {
        $(this).val($(this).val().toUpperCase());
    });

    // Date picker enhancement
    $('input[type="date"]').each(function () {
        if (!$(this).val()) {
            $(this).val(new Date().toISOString().split('T')[0]);
        }
    });

    // Loading overlay for AJAX requests
    $(document).ajaxStart(function () {
        $('body').append('<div class="loading-overlay"><div class="loading"></div></div>');
    });

    $(document).ajaxStop(function () {
        $('.loading-overlay').remove();
    });

    // Responsive table wrapper
    $('table').wrap('<div class="table-responsive"></div>');

    // Auto-save form data to localStorage
    $('form input, form textarea, form select').on('change', function () {
        var formId = $(this).closest('form').attr('id');
        if (formId) {
            var formData = $(this).closest('form').serialize();
            localStorage.setItem('form_' + formId, formData);
        }
    });

    // Restore form data from localStorage
    $('form[id]').each(function () {
        var formId = $(this).attr('id');
        var savedData = localStorage.getItem('form_' + formId);
        if (savedData) {
            // Parse and restore form data
            var params = new URLSearchParams(savedData);
            var form = this;
            params.forEach(function (value, key) {
                var field = $(form).find('[name="' + key + '"]');
                if (field.length && !field.val()) {
                    field.val(value);
                }
            });
        }
    });

    // Clear saved form data on successful submission
    $('form').on('submit', function () {
        var formId = $(this).attr('id');
        if (formId) {
            localStorage.removeItem('form_' + formId);
        }
    });

    // =================================================================
    // NEW FUNCTIONS ADDED FOR FIXING BALANCE, TRANSACTIONS & METER DATA
    // =================================================================

    // Function to refresh transaction history
    function refreshTransactions() {
        console.log('Refreshing transactions...');
        
        var csrftoken = getCookie('csrftoken');

        $.ajax({
            url: '/api/wallet/transactions/',
            method: 'GET',
            headers: {
                'X-CSRFToken': csrftoken,
                'Cache-Control': 'no-cache'
            },
            xhrFields: {
                withCredentials: true
            },
            success: function (data) {
                if (data && (data.transactions || Array.isArray(data))) {
                    var transactions = data.transactions || data;
                    console.log('Transactions received:', transactions.length);
                    updateTransactionTable(transactions);
                } else {
                    console.warn('Invalid transaction data received:', data);
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching transactions:', error);
                
                // Try without trailing slash
                if (xhr.status === 404) {
                    $.ajax({
                        url: '/api/wallet/transactions',
                        method: 'GET',
                        success: function(fallbackData) {
                            if (fallbackData && (fallbackData.transactions || Array.isArray(fallbackData))) {
                                var transactions = fallbackData.transactions || fallbackData;
                                updateTransactionTable(transactions);
                            }
                        }
                    });
                }
            }
        });
    }
    window.refreshTransactions = refreshTransactions;   // <-- ADD THIS


    // Function to update transaction table
    function updateTransactionTable(transactions) {
        // Find transaction tables on the page
        var $tableBody = $('#transaction-history tbody, .transaction-table tbody, .transactions-table tbody');
        
        if ($tableBody.length === 0) {
            // Create transaction table if missing on dashboard
            if ($('.dashboard').length || $('.wallet-page').length) {
                createTransactionTableIfMissing();
                $tableBody = $('#transaction-history tbody');
            }
        }

        if ($tableBody.length) {
            $tableBody.empty();

            if (!transactions || transactions.length === 0) {
                $tableBody.append('<tr><td colspan="6" class="text-center">No transactions found</td></tr>');
                return;
            }

            // Limit to recent transactions
            var recentTransactions = transactions.slice(0, 10);

            recentTransactions.forEach(function (tx, index) {
                var date = new Date(tx.created_at || tx.date || tx.transaction_date);
                var formattedDate = date.toLocaleDateString('en-GB', {
                    day: '2-digit',
                    month: 'short',
                    year: 'numeric'
                }) + ' ' + date.toLocaleTimeString('en-GB', {
                    hour: '2-digit',
                    minute: '2-digit'
                });

                var type = tx.type || (tx.amount < 0 ? 'DEBIT' : 'CREDIT');
                var amount = parseFloat(tx.amount || 0);
                var method = tx.method || tx.payment_method || 'Wallet';
                var status = tx.status || 'COMPLETED';
                var description = tx.description || '';

                // Build table row
                var row = '<tr>';
                row += '<td>' + formattedDate + '</td>';
                row += '<td><span class="badge ' + (type === 'CREDIT' ? 'badge-success' : 'badge-danger') + '">' + type + '</span></td>';
                
                // Add description column
                row += '<td>' + (description.substring(0, 30) + (description.length > 30 ? '...' : '')) + '</td>';
                
                row += '<td class="' + (amount >= 0 ? 'text-success' : 'text-danger') + '">';
                row += (amount >= 0 ? '+' : '') + '₹' + Math.abs(amount).toFixed(2);
                row += '</td>';
                
                row += '<td>' + method + '</td>';
                
                // Status badge
                var statusClass = 'badge-success';
                if (status.toLowerCase().includes('pending')) statusClass = 'badge-warning';
                if (status.toLowerCase().includes('failed') || status.toLowerCase().includes('cancel')) statusClass = 'badge-danger';
                
                row += '<td><span class="badge ' + statusClass + '">' + status + '</span></td>';
                row += '</tr>';

                $tableBody.append(row);
            });

            console.log('Transaction table updated with ' + recentTransactions.length + ' records');
        }
    }

    // Function to create transaction table if missing
    function createTransactionTableIfMissing() {
        if ($('#transaction-history').length === 0 && ($('.dashboard').length || $('.wallet-page').length)) {
            var tableHtml = `
                <div class="card mt-3">
                    <div class="card-header d-flex justify-content-between align-items-center">
                        <h5 class="card-title mb-0">Recent Transactions</h5>
                        <button class="btn btn-sm btn-primary" onclick="refreshTransactions()">
                            <i class="fas fa-sync-alt"></i> Refresh
                        </button>
                    </div>
                    <div class="card-body p-0">
                        <div class="table-responsive">
                            <table class="table table-hover mb-0" id="transaction-history">
                                <thead class="thead-light">
                                    <tr>
                                        <th>DATE & TIME</th>
                                        <th>TYPE</th>
                                        <th>DESCRIPTION</th>
                                        <th>AMOUNT</th>
                                        <th>METHOD</th>
                                        <th>STATUS</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td colspan="6" class="text-center py-4">
                                            <div class="spinner-border spinner-border-sm text-primary" role="status">
                                                <span class="sr-only">Loading...</span>
                                            </div>
                                            Loading transactions...
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;

            // Insert in appropriate location
            if ($('.content-area').length) {
                $('.content-area').append(tableHtml);
            } else if ($('.main-content').length) {
                $('.main-content').append(tableHtml);
            } else if ($('.container-fluid').length) {
                $('.container-fluid').append(tableHtml);
            } else {
                $('main').append(tableHtml);
            }
        }
    }

    // Function to load meter data
    function loadMeterData() {
        console.log('Loading meter data...');
        
        var csrftoken = getCookie('csrftoken');
        
        // Try multiple API endpoints in sequence
        var apiEndpoints = [
            '/api/user/meters/',
            '/api/meters/',
            '/api/devices/',
            '/api/water-meters/'
        ];

        var currentEndpointIndex = 0;

        function tryNextEndpoint() {
            if (currentEndpointIndex >= apiEndpoints.length) {
                console.log('All meter API endpoints failed, trying fallback...');
                loadMetersFromTransactions();
                return;
            }

            var endpoint = apiEndpoints[currentEndpointIndex];
            currentEndpointIndex++;

            console.log('Trying meter endpoint:', endpoint);
            
            $.ajax({
                url: endpoint,
                method: 'GET',
                headers: {
                    'X-CSRFToken': csrftoken
                },
                xhrFields: {
                    withCredentials: true
                },
                success: function (data) {
                    if (data && (Array.isArray(data) || (data.meters && Array.isArray(data.meters)))) {
                        var meters = Array.isArray(data) ? data : data.meters;
                        console.log('Meter data loaded from', endpoint, ':', meters.length, 'meters');
                        updateMetersDisplay(meters);
                    } else {
                        console.warn('Invalid meter data from', endpoint, ':', data);
                        tryNextEndpoint();
                    }
                },
                error: function(xhr, status, error) {
                    console.warn('Failed to load meters from', endpoint, ':', error);
                    tryNextEndpoint();
                }
            });
        }

        tryNextEndpoint();
    }
    window.loadMeterData = loadMeterData;               // <-- ADD THIS


    // Function to load meter data from transaction history (fallback)
    function loadMetersFromTransactions() {
        console.log('Loading meters from transaction history...');
        
        var csrftoken = getCookie('csrftoken');
        
        $.ajax({
            url: '/api/wallet/transactions/',
            method: 'GET',
            headers: {
                'X-CSRFToken': csrftoken
            },
            xhrFields: {
                withCredentials: true
            },
            success: function (data) {
                if (data && (data.transactions || Array.isArray(data))) {
                    var transactions = data.transactions || data;
                    var metersMap = {};

                    // Extract unique meters from transactions
                    transactions.forEach(function (tx) {
                        var deviceId = tx.device_id || tx.water_device_id || tx.meter_id;
                        if (deviceId) {
                            if (!metersMap[deviceId]) {
                                metersMap[deviceId] = {
                                    device_id: deviceId,
                                    name: tx.device_name || tx.water_device_name || 'Meter ' + deviceId,
                                    last_reading: tx.reading || tx.water_liters_consumed || 0,
                                    last_reading_date: tx.reading_date || tx.water_reading_date || tx.created_at,
                                    total_consumption: 0,
                                    total_spent: 0,
                                    status: 'Active'
                                };
                            }

                            // Update totals
                            if (tx.water_liters_consumed) {
                                metersMap[deviceId].total_consumption += parseFloat(tx.water_liters_consumed || 0);
                            }
                            if (tx.amount) {
                                metersMap[deviceId].total_spent += Math.abs(parseFloat(tx.amount || 0));
                            }
                        }
                    });

                    // Convert to array
                    var meters = Object.values(metersMap);
                    if (meters.length > 0) {
                        console.log('Loaded', meters.length, 'meters from transaction history');
                        updateMetersDisplay(meters);
                    } else {
                        showNoMetersMessage();
                    }
                } else {
                    showNoMetersMessage();
                }
            },
            error: function() {
                showNoMetersMessage();
            }
        });
    }

    function showNoMetersMessage() {
        var $meterContainer = $('#meters-table, .meters-container, .devices-container');
        if ($meterContainer.length) {
            $meterContainer.html(`
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i> No meters found. 
                    <a href="#" class="alert-link" data-toggle="modal" data-target="#addMeterModal">Add your first meter</a>
                </div>
            `);
        }
    }

    // Function to update meters display
    function updateMetersDisplay(meters) {
        // Look for meter table
        var $meterTable = $('#meters-table, .meters-table');
        var $meterContainer = $('.meters-container, .devices-container');
        
        if ($meterTable.length) {
            var $tbody = $meterTable.find('tbody');
            if ($tbody.length === 0) {
                $meterTable.append('<tbody></tbody>');
                $tbody = $meterTable.find('tbody');
            }
            
            $tbody.empty();
            
            if (meters.length === 0) {
                $tbody.append('<tr><td colspan="8" class="text-center">No meters found</td></tr>');
                return;
            }
            
            meters.forEach(function (meter, index) {
                var lastUpdate = meter.last_reading_date ? 
                    new Date(meter.last_reading_date).toLocaleDateString('en-GB', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric'
                    }) : 'Never';
                
                var row = '<tr>';
                row += '<td>' + (index + 1) + '</td>';
                row += '<td>' + (meter.device_name || meter.name || 'Meter ' + (index + 1)) + '</td>';
                row += '<td><code>' + (meter.device_id || meter.id || 'N/A') + '</code></td>';
                row += '<td>' + (meter.current_reading || meter.last_reading || '0.00') + ' L</td>';
                row += '<td>' + (meter.total_consumption || '0.00') + ' L</td>';
                row += '<td>₹' + (meter.total_spent || '0.00').toFixed(2) + '</td>';
                row += '<td><span class="badge badge-success">' + (meter.status || 'Active') + '</span></td>';
                row += '<td class="text-muted">' + lastUpdate + '</td>';
                row += '</tr>';
                
                $tbody.append(row);
            });
            
            console.log('Updated meter table with', meters.length, 'meters');
        }
        else if ($meterContainer.length) {
            // Create cards for meters
            $meterContainer.empty();
            
            if (meters.length === 0) {
                $meterContainer.html('<div class="col-12"><div class="alert alert-info">No meters found</div></div>');
                return;
            }
            
            meters.forEach(function (meter, index) {
                var lastUpdate = meter.last_reading_date ? 
                    new Date(meter.last_reading_date).toLocaleDateString('en-GB', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric'
                    }) : 'Never';
                
                var cardHtml = `
                    <div class="col-md-4 mb-4">
                        <div class="card meter-card h-100">
                            <div class="card-header bg-primary text-white">
                                <h6 class="card-title mb-0">
                                    <i class="fas fa-water mr-2"></i>
                                    ${meter.device_name || meter.name || 'Water Meter ' + (index + 1)}
                                </h6>
                            </div>
                            <div class="card-body">
                                <div class="row">
                                    <div class="col-12 mb-2">
                                        <small class="text-muted">Device ID</small>
                                        <p class="mb-0 font-weight-bold">${meter.device_id || meter.id || 'N/A'}</p>
                                    </div>
                                    <div class="col-6 mb-2">
                                        <small class="text-muted">Current Reading</small>
                                        <p class="mb-0">${meter.current_reading || meter.last_reading || '0.00'} L</p>
                                    </div>
                                    <div class="col-6 mb-2">
                                        <small class="text-muted">Total Consumption</small>
                                        <p class="mb-0">${meter.total_consumption || '0.00'} L</p>
                                    </div>
                                    <div class="col-6">
                                        <small class="text-muted">Total Spent</small>
                                        <p class="mb-0">₹${(meter.total_spent || '0.00').toFixed(2)}</p>
                                    </div>
                                    <div class="col-6">
                                        <small class="text-muted">Status</small>
                                        <p class="mb-0"><span class="badge badge-success">${meter.status || 'Active'}</span></p>
                                    </div>
                                </div>
                            </div>
                            <div class="card-footer bg-transparent">
                                <small class="text-muted">
                                    <i class="far fa-clock mr-1"></i>
                                    Last updated: ${lastUpdate}
                                </small>
                            </div>
                        </div>
                    </div>
                `;
                
                $meterContainer.append(cardHtml);
            });
        }
    }

    // Function to connect to WebSocket for real-time updates
    function connectWebSocket() {
        // Get user ID from meta tag, hidden input, or data attribute
        var userId = $('meta[name="user-id"]').attr('content') || 
                     $('#user-id').val() || 
                     $('body').data('user-id');
        
        if (!userId) {
            console.log('User ID not found, WebSocket connection skipped');
            return;
        }
        
        // Determine WebSocket protocol
        var protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        var host = window.location.host;
        
        // Connect to usage updates
        var usageWsUrl = protocol + host + '/ws/usage-updates/' + userId + '/';
        var paymentWsUrl = protocol + host + '/ws/payment-updates/' + userId + '/';
        
        try {
            // Connect to usage WebSocket
            var usageSocket = new WebSocket(usageWsUrl);
            
            usageSocket.onopen = function () {
                console.log('Usage WebSocket connected');
            };
            
            usageSocket.onmessage = function (e) {
                try {
                    var data = JSON.parse(e.data);
                    console.log('Usage WebSocket message:', data);
                    
                    if (data.type === 'usage_update') {
                        WaterBilling.showNotification('Water usage updated: ' + data.message, 'info');
                        loadMeterData(); // Refresh meter data
                    }
                } catch (error) {
                    console.error('Error parsing usage WebSocket message:', error);
                }
            };
            
            usageSocket.onclose = function () {
                console.log('Usage WebSocket disconnected. Reconnecting in 10 seconds...');
                setTimeout(connectWebSocket, 10000);
            };
            
            usageSocket.onerror = function (error) {
                console.error('Usage WebSocket error:', error);
            };
            
            // Store WebSocket for later reference
            window.usageWebSocket = usageSocket;
            
            // Connect to payment WebSocket
            var paymentSocket = new WebSocket(paymentWsUrl);
            
            paymentSocket.onopen = function () {
                console.log('Payment WebSocket connected');
            };
            
            paymentSocket.onmessage = function (e) {
                try {
                    var data = JSON.parse(e.data);
                    console.log('Payment WebSocket message:', data);
                    
                    if (data.type === 'payment_update' || data.message && data.message.includes('payment')) {
                        refreshBalance();
                        refreshTransactions();
                        WaterBilling.showNotification(data.message || 'Payment status updated', 'success');
                    }
                } catch (error) {
                    console.error('Error parsing payment WebSocket message:', error);
                }
            };
            
            paymentSocket.onclose = function () {
                console.log('Payment WebSocket disconnected');
                setTimeout(function() {
                    if (paymentSocket.readyState === WebSocket.CLOSED) {
                        var newPaymentSocket = new WebSocket(paymentWsUrl);
                        window.paymentWebSocket = newPaymentSocket;
                    }
                }, 10000);
            };
            
            paymentSocket.onerror = function (error) {
                console.error('Payment WebSocket error:', error);
            };
            
            window.paymentWebSocket = paymentSocket;
            
        } catch (error) {
            console.error('WebSocket connection failed:', error);
        }
    }
    window.connectWebSocket = connectWebSocket;         // <-- ADD THIS

    // Function to check for payment success in URL
    function checkPaymentSuccess() {
        var urlParams = new URLSearchParams(window.location.search);
        
        if (urlParams.has('payment') && urlParams.get('payment') === 'success') {
            // Show success message
            WaterBilling.showNotification('Payment successful! Your balance has been updated.', 'success');
            
            // Refresh data
            setTimeout(refreshBalance, 1000);
            setTimeout(refreshTransactions, 1500);
            setTimeout(loadMeterData, 2000);
            
            // Clean URL
            var newUrl = window.location.pathname;
            window.history.replaceState({}, document.title, newUrl);
        }
        
        if (urlParams.has('recharge') && urlParams.get('recharge') === 'success') {
            WaterBilling.showNotification('Wallet recharge successful!', 'success');
            setTimeout(refreshBalance, 1000);
            
            var newUrl = window.location.pathname;
            window.history.replaceState({}, document.title, newUrl);
        }
    }

    // Function to setup meter configuration form
    function setupMeterConfiguration() {
        $('form[id*="meter"], .meter-form').on('submit', function (e) {
            var deviceId = $(this).find('input[name="device_id"], input[name="deviceId"]').val();
            if (deviceId) {
                localStorage.setItem('last_configured_device', deviceId);
                
                // Show success message after form submission (assuming it will be successful)
                setTimeout(function() {
                    WaterBilling.showNotification('Meter configured successfully!', 'success');
                    setTimeout(loadMeterData, 2000);
                }, 1500);
            }
        });
    }

    // Initialize new features
    function initializeNewFeatures() {
        var currentPath = window.location.pathname;
        var isDashboard = currentPath.includes('/dashboard') || currentPath === '/';
        var isWallet = currentPath.includes('/wallet') || currentPath.includes('/payment');
        var isMeters = currentPath.includes('/meter') || currentPath.includes('/device');
        
        console.log('Initializing features for path:', currentPath);
        
        // Always refresh balance on relevant pages
        if (isDashboard || isWallet) {
            refreshBalance();
            
            // Set up periodic refresh (every 30 seconds)
            setInterval(refreshBalance, 30000);
            
            // Connect WebSocket for real-time updates
            if (isDashboard) {
                setTimeout(connectWebSocket, 2000);
            }
        }
        
        // Load transactions on dashboard and wallet pages
        if (isDashboard || isWallet) {
            setTimeout(refreshTransactions, 1000);
            setInterval(refreshTransactions, 45000);
        }
        
        // Load meter data on meter pages or dashboard
        if (isMeters || isDashboard) {
            setTimeout(loadMeterData, 1500);
            setInterval(loadMeterData, 60000); // Every minute
        }
        
        // Check for payment success
        checkPaymentSuccess();
        
        // Set up meter configuration
        if (currentPath.includes('/configure') || currentPath.includes('/add-meter') || 
            currentPath.includes('/meter/add')) {
            setupMeterConfiguration();
        }
        
        // Create transaction table if missing on dashboard
        if (isDashboard) {
            setTimeout(createTransactionTableIfMissing, 2000);
        }
        
        // Add cache busting to AJAX calls
        $.ajaxSetup({
            cache: false,
            headers: {
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache"
            }
        });
    }

    // Initialize new features after page load
    setTimeout(initializeNewFeatures, 1000);

    // Handle page visibility change (refresh data when tab becomes visible)
    document.addEventListener('visibilitychange', function() {
        if (!document.hidden) {
            // Tab became visible, refresh data
            var currentPath = window.location.pathname;
            if (currentPath.includes('/dashboard') || currentPath === '/') {
                refreshBalance();
                refreshTransactions();
            }
        }
    });

});

// Global utility functions
window.WaterBilling = {

    // Format currency
    formatCurrency: function (amount) {
        return '₹' + parseFloat(amount).toFixed(2);
    },

    // Format consumption
    formatConsumption: function (consumption) {
        return parseFloat(consumption).toFixed(2) + ' m³';
    },

    // Calculate billing amount
    calculateBilling: function (consumption, rate, penalty = 0) {
        var amount = consumption * rate;
        return amount + penalty;
    },

    // Show notification
    showNotification: function (message, type = 'info') {
        // Remove existing alerts first
        $('.wbms-alert').remove();
        
        var alertClass = 'alert-' + type;
        var alertIcon = 'info-circle';
        
        switch(type) {
            case 'success': alertIcon = 'check-circle'; break;
            case 'warning': alertIcon = 'exclamation-triangle'; break;
            case 'danger': alertIcon = 'exclamation-circle'; break;
            case 'info': alertIcon = 'info-circle'; break;
        }
        
        var alert = $(`
            <div class="alert ${alertClass} alert-dismissible fade show wbms-alert" role="alert" style="position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px;">
                <i class="fas fa-${alertIcon} mr-2"></i>
                ${message}
                <button type="button" class="close" data-dismiss="alert">
                    <span>&times;</span>
                </button>
            </div>
        `);
        
        $('body').append(alert);
        
        // Auto dismiss after 5 seconds
        setTimeout(function () {
            alert.alert('close');
        }, 5000);
        
        return alert;
    },

    // Confirm action
    confirmAction: function (message, callback) {
        if (confirm(message)) {
            callback();
        }
    },

    // Refresh balance manually
    refreshBalance: function () {
        if (typeof refreshBalance === 'function') {
            refreshBalance();
            this.showNotification('Refreshing balance...', 'info');
        }
    },

    // Force update all data
    forceUpdate: function () {
        if (typeof refreshBalance === 'function') refreshBalance();
        if (typeof refreshTransactions === 'function') refreshTransactions();
        if (typeof loadMeterData === 'function') loadMeterData();
        
        this.showNotification('Refreshing all data...', 'info');
    },

    // Clear cache and reload
    clearCacheAndReload: function () {
        var keys = Object.keys(localStorage);
        keys.forEach(function (key) {
            if (key.startsWith('form_') || key.startsWith('last_')) {
                localStorage.removeItem(key);
            }
        });
        
        localStorage.removeItem('activeMenu');
        
        window.location.reload(true);
    },

    // Load meter data manually
    loadMeterData: function () {
        if (typeof loadMeterData === 'function') {
            loadMeterData();
            this.showNotification('Loading meter data...', 'info');
        }
    },

    // Load transactions manually
    loadTransactions: function () {
        if (typeof refreshTransactions === 'function') {
            refreshTransactions();
            this.showNotification('Loading transactions...', 'info');
        }
    },

    // Make payment
    makePayment: function(amount, description) {
        this.showNotification('Processing payment of ₹' + amount + '...', 'info');
        // This would typically open a payment modal or redirect
        console.log('Payment initiated:', amount, description);
    },

    // Check connectivity
    checkConnectivity: function() {
        if (!navigator.onLine) {
            this.showNotification('You are offline. Some features may not work.', 'warning');
            return false;
        }
        return true;
    }

};

// Add cache control meta tags dynamically
if (!$('meta[http-equiv="Cache-Control"]').length) {
    $('head').append(
        '<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">' +
        '<meta http-equiv="Pragma" content="no-cache">' +
        '<meta http-equiv="Expires" content="0">'
    );
}

// Add global error handler
window.onerror = function(msg, url, lineNo, columnNo, error) {
    console.error('JavaScript Error:', msg, 'at', url, ':', lineNo);
    // Don't show error to user in production
    return false;
};

// Make functions globally available (already done above for refreshBalance)
// window.refreshTransactions = refreshTransactions;
// window.loadMeterData = loadMeterData;
// window.connectWebSocket = connectWebSocket;
window.getCookie = getCookie;

// Initialize when DOM is ready
$(function() {
    console.log('Water Billing Management System - Custom JS Loaded');
    
    // Check connectivity on load
    if (!WaterBilling.checkConnectivity()) {
        // Try to refresh when back online
        window.addEventListener('online', function() {
            WaterBilling.showNotification('You are back online. Refreshing data...', 'success');
            setTimeout(function() {
                if (typeof refreshBalance === 'function') refreshBalance();
            }, 1000);
        });
    }
});