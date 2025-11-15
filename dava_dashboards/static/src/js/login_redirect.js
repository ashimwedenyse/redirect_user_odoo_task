odoo.define('dava_dashboards.login_redirect', function (require) {
    "use strict";
    // Temporary client-side mitigation: ignore noisy IndexedDB 'transaction' closing
    // errors that surface as unhandled promise rejections in some browsers when
    // the server is restarted while the client is active. This prevents a flood
    // of console errors while we investigate server-side causes.
    try {
        window.addEventListener('unhandledrejection', function (ev) {
            try {
                var reason = ev && ev.reason;
                if (!reason) { return; }
                var name = reason.name || '';
                var msg = reason.message || '';
                if (name === 'InvalidStateError' || msg.indexOf('database connection is closing') !== -1 || msg.indexOf('Failed to execute \"transaction\" on \"IDBDatabase\"') !== -1) {
                    // suppress and prevent default reporting
                    console.debug('dava_dashboards: suppressed IndexedDB InvalidStateError', reason);
                    try { ev.preventDefault(); } catch (e) {}
                }
            } catch (e) {
                // swallow
            }
        });
        window.addEventListener('error', function (ev) {
            try {
                var err = ev && ev.error;
                if (!err) { return; }
                var name = err.name || '';
                var msg = err.message || '';
                if (name === 'InvalidStateError' || msg.indexOf('database connection is closing') !== -1) {
                    console.debug('dava_dashboards: suppressed IndexedDB error event', err);
                    ev.preventDefault && ev.preventDefault();
                }
            } catch (e) {}
        });
    } catch (e) {}

    var WebClient = require('web.WebClient');

    WebClient.include({
        start: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function (res) {
                try {
                    var path = window.location.pathname || '';
                    // Only run when landing on /web (or prefix) and no existing hash
                    if (path.indexOf('/web') === 0 && !window.location.hash) {
                        // Call the diagnostic endpoint which returns computed target JSON
                        // If not logged in this will return 401 and we simply ignore.
                        fetch('/dava_dashboards/test_target', { credentials: 'same-origin' }).then(function (response) {
                            if (!response.ok) {
                                return null;
                            }
                            return response.json();
                        }).then(function (data) {
                            try {
                                if (!data) {
                                    return;
                                }
                                var target = data.target || null;
                                if (!target) {
                                    return;
                                }
                                if (target.type === 'action' && target.id) {
                                    window.location.replace('/web#action=' + target.id);
                                } else if (target.type === 'page' && target.page) {
                                    window.location.replace('/dava_dashboards/page/' + target.page);
                                }
                            } catch (e) {
                                console.error('dava_dashboards: error processing redirect target', e);
                            }
                        }).catch(function (err) {
                            // ignore fetch errors (not logged in or endpoint missing)
                        });
                    }
                } catch (e) {
                    console.error('dava_dashboards: redirect error', e);
                }
                return res;
            });
        },
    });
});

