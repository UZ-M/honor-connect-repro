// Run only at the normal Windows main window's first ready-to-show event.
function revealWorkspace(win) {
    const wc = win.webContents;
    let done = false;
    function reveal() {
        if (done) return;
        done = true;
        clearTimeout(limit);
        if (win.isDestroyed() || win.isMinimized() || win.isVisible()) return;
        try {
            win.setOpacity(0);
            win.show();
            const start = Date.now();
            function step() {
                if (win.isDestroyed()) return;
                const t = Math.min(1, Math.max(0, (Date.now() - start) / 150));
                win.setOpacity(t * t * (3 - 2 * t));
                if (t < 1) setTimeout(step, 15);
            }
            setTimeout(step, 16);
            setTimeout(() => { if (!win.isDestroyed()) win.setOpacity(1); }, 300);
        } catch {
            if (!win.isDestroyed()) {
                try { win.setOpacity(1); } catch {}
                win.show();
            }
        }
    }
    const limit = setTimeout(reveal, 1850);
    // Check geometry only. No device data, text or screen capture.
    function layout() {
        const visible = selector => {
            const rect = document.querySelector(selector)?.getBoundingClientRect();
            return !!rect && rect.width > 2 && rect.height > 2;
        };
        return visible('#root .sortListItemContainer .appName') &&
            visible('#root .small-cards-container .small-card-title');
    }
    const code = '(' + layout.toString() + ')()';
    let consecutive = 0;
    async function checkLayout() {
        if (done || win.isDestroyed()) return;
        try {
            const ready = await wc.executeJavaScriptInIsolatedWorld(1001, [{code}]);
            consecutive = ready ? consecutive + 1 : 0;
            if (!done) setTimeout(consecutive >= 2 ? reveal : checkLayout, 40);
        } catch { /* timeout keeps login and error windows usable */ }
    }
    checkLayout();
}
