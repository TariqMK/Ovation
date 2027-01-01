"""Colours the menu bar on Windows. The web view library darkens the title bar, but leaves the menus light."""

import logging

log = logging.getLogger(__name__)

# From static/app.css, with the same names. hover is its --sel over --side and --raise, as Windows needs a solid colour.
LIGHT = {"side": "#ececed", "raise": "#ffffff", "tx": "#1b1b1d", "hover": "#dbdbdc", "line": "#d4d4d6"}
DARK = {"side": "#19191b", "raise": "#2a2a2d", "tx": "#ededee", "hover": "#3d3d40", "line": "#47474a"}


def follow_system(window) -> None:
    """Match the menus to the system's light or dark look now, and each time it changes. Runs before the window shows."""
    try:
        _follow_system(window.native)
    except Exception:  # the menus still work in Windows' own colours
        log.exception("The menu bar couldn't be coloured")


def _follow_system(form) -> None:
    from Microsoft.Win32 import SystemEvents, UserPreferenceChangedEventHandler
    from System import Action
    from System.Drawing import ColorTranslator, Pen, Rectangle, SolidBrush
    from System.Windows.Forms import MenuStrip, SystemInformation, ToolStripProfessionalRenderer

    bar = next(c for c in form.Controls if isinstance(c, MenuStrip))
    usual = bar.Renderer
    now = {}

    def fill(e, name, area):
        brush = SolidBrush(now[name])
        e.Graphics.FillRectangle(brush, area)
        brush.Dispose()

    def under(strip):
        return "raise" if strip.IsDropDown else "side"

    def background(_, e):
        fill(e, under(e.ToolStrip), e.AffectedBounds)

    def margin(_, e):  # the column for icons, which these menus don't have
        fill(e, "raise", e.AffectedBounds)

    def item(_, e):
        on = e.Item.Selected or e.Item.Pressed
        fill(e, "hover" if on else under(e.ToolStrip), Rectangle(0, 0, e.Item.Width, e.Item.Height))

    def separator(_, e):
        wide, high = e.Item.Width, e.Item.Height
        fill(e, "raise", Rectangle(0, 0, wide, high))
        fill(e, "line", Rectangle(8, high // 2, wide - 16, 1))

    def border(_, e):
        if e.ToolStrip.IsDropDown:
            fill(e, "hover", e.ConnectedArea)  # where the list meets its heading
            pen = Pen(now["line"])
            e.Graphics.DrawRectangle(pen, 0, 0, e.ToolStrip.Width - 1, e.ToolStrip.Height - 1)
            pen.Dispose()

    # Each of these paints over what the usual renderer has just drawn
    ours = ToolStripProfessionalRenderer()
    ours.RoundedEdges = False
    ours.RenderToolStripBackground += background
    ours.RenderImageMargin += margin
    ours.RenderMenuItemBackground += item
    ours.RenderSeparator += separator
    ours.RenderToolStripBorder += border

    def colour():
        if form.IsDisposed:
            return
        contrast = SystemInformation.HighContrast  # the user's own colours win
        now.update({k: ColorTranslator.FromHtml(v) for k, v in (DARK if form.is_dark_theme() else LIGHT).items()})
        bar.Renderer = usual if contrast else ours
        for menu in bar.Items:
            menu.DropDown.Renderer = bar.Renderer
            for entry in [menu, *menu.DropDownItems]:
                if contrast:
                    entry.ResetForeColor()
                else:
                    entry.ForeColor = now["tx"]
        bar.Invalidate(True)

    def changed(_, e):
        try:
            if not form.IsDisposed:
                form.BeginInvoke(Action(colour))
        except Exception:
            log.exception("The menu bar couldn't change colour")

    colour()
    watch = UserPreferenceChangedEventHandler(changed)
    SystemEvents.UserPreferenceChanged += watch

    def closed(*_):  # the event belongs to Windows, not to this window
        SystemEvents.UserPreferenceChanged -= watch

    form.FormClosed += closed
