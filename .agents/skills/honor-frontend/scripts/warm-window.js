function installWarmWindow(win, quitting) {
    let closingSession = false;
    let hiding = false;
    win.on('query-session-end', () => { closingSession = true; });
    return () => {
        if (closingSession || quitting() || hiding || win.isDestroyed() ||
            !win.isVisible() || win.isMinimized() || !win.isFocused() ||
            win.webContents.isCrashed() || win.webContents.isLoadingMainFrame()) return false;
        try {
            hiding = true;
            win.hide();
            return !win.isVisible();
        } catch {
            return false;
        } finally {
            hiding = false;
        }
    };
}
