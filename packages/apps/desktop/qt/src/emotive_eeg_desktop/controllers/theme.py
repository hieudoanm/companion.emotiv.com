"""Linear-inspired dark design tokens exposed to QML."""

from PySide6.QtCore import Property, QObject, Signal


class Theme(QObject):
    changed = Signal()

    @staticmethod
    def _prop(value: str, notify):
        return Property(str, lambda self: value, notify=notify)

    bg = _prop("#08090D", changed)
    sidebarBg = _prop("#0C0E13", changed)
    surface = _prop("#10131A", changed)
    surfaceAlt = _prop("#151923", changed)
    hover = _prop("#1D2230", changed)
    text = _prop("#F7F8FA", changed)
    textSecondary = _prop("#A6ADBB", changed)
    textMuted = _prop("#626C7D", changed)
    border = _prop("#222736", changed)
    line = _prop("#181C27", changed)
    accent = _prop("#5E6AD2", changed)
    accentSoft = _prop("#252A56", changed)
    cyan = _prop("#4CB8FF", changed)
    violet = _prop("#8B5CF6", changed)
    success = _prop("#4ADE80", changed)
    warning = _prop("#FACC15", changed)
    error = _prop("#F87171", changed)
