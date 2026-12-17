// Only a visible, ordinary Windows workspace can be parked. Background quit,
// shutdown, and explicit app.quit() keep the vendor's original exit handler.
function installWarmWindow(win, quitting) {
    let closingSession = false;
    let parked = false;
    const reset = () => {
        if (parked && !win.isDestroyed()) {
            win.setSkipTaskbar(false);
            parked = false;
        }
    };
    win.on('query-session-end', () => { closingSession = true; });
    win.on('restore', reset);
    win.on('show', reset);
    win.on('focus', reset);
    return () => {
        if (closingSession || quitting() || parked || win.isDestroyed() ||
            !win.isVisible() || win.isMinimized() || !win.isFocused() ||
            win.webContents.isCrashed() || win.webContents.isLoadingMainFrame()) return false;
        try {
            parked = true;
            win.setSkipTaskbar(true);
            win.minimize();
            return true;
        } catch {
            reset();
            return false;
        }
    };
}
