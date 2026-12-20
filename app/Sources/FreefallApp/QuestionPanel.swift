import AppKit
import FreefallCore

/// Stays above the game without taking focus or intercepting typing.
final class QuestionPanel {
    private var panel: NSPanel?
    private var taskID: String?
    private var lastQuestion: String?

    func clear() {
        panel?.orderOut(nil)
        panel = nil
        taskID = nil
        lastQuestion = nil
    }

    func update(_ task: FreefallCore.TaskUpdated, shortcut: String) {
        guard task.state == "active", let raw = task.question, !raw.isEmpty else {
            if task.task_id == taskID || task.state == "active" { clear() }
            return
        }
        guard taskID != task.task_id || raw != lastQuestion else { return }
        clear()
        guard let screen = NSScreen.screens.first(where: { $0.frame.contains(NSEvent.mouseLocation) }) ?? NSScreen.main else { return }
        taskID = task.task_id
        lastQuestion = raw
        let area = screen.visibleFrame
        let width = min(730, area.width - 32)
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        let question = text.prefix(4).uppercased() == "ASK:" ? String(text.dropFirst(4)).trimmingCharacters(in: .whitespacesAndNewlines) : text
        let inset: CGFloat = 24
        let inner = width - 2 * inset
        let heading = NSTextField(labelWithString: "Freefall  •  Waiting for your answer")
        heading.font = .systemFont(ofSize: 17, weight: .bold)
        heading.textColor = .systemOrange
        let hint = NSTextField(wrappingLabelWithString: "Hold \(shortcut) to reply or type in Freefall.   •   Esc twice to stop")
        hint.font = .systemFont(ofSize: 15, weight: .medium)
        hint.textColor = .init(white: 0.84, alpha: 1)
        let body = NSTextField(wrappingLabelWithString: question.isEmpty ? raw : question)
        body.font = .systemFont(ofSize: 25, weight: .semibold)
        body.textColor = .white
        body.lineBreakMode = .byWordWrapping
        body.maximumNumberOfLines = 0
        func measure(_ label: NSTextField, _ w: CGFloat) -> CGFloat {
            ceil(label.cell!.cellSize(forBounds: NSRect(x: 0, y: 0, width: w, height: 100000)).height) + 4
        }
        let full = measure(body, inner - 16)
        let visible = min(full, area.height * 0.42)
        let footer = measure(hint, inner)
        let height = 88 + footer + visible
        let rect = NSRect(x: area.midX - width/2, y: area.maxY - height - 24, width: width, height: height)
        let p = NSPanel(contentRect: rect, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        p.level = .statusBar
        p.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
        p.hidesOnDeactivate = false
        p.isMovableByWindowBackground = true
        p.isOpaque = false
        p.backgroundColor = .clear
        p.hasShadow = true
        let root = NSView(frame: NSRect(origin: .zero, size: rect.size))
        root.wantsLayer = true
        root.layer?.backgroundColor = NSColor(calibratedWhite: 0.09, alpha: 0.98).cgColor
        root.layer?.cornerRadius = 20
        root.layer?.borderWidth = 2
        root.layer?.borderColor = NSColor.systemOrange.cgColor
        heading.frame = NSRect(x: inset, y: height - 44, width: inner, height: 26)
        hint.frame = NSRect(x: inset, y: 17, width: inner, height: footer)
        let scroll = NSScrollView(frame: NSRect(x: inset, y: footer + 30, width: inner, height: visible))
        scroll.drawsBackground = false
        scroll.hasVerticalScroller = full > visible
        body.frame = NSRect(x: 0, y: 0, width: inner - 16, height: full)
        scroll.documentView = body
        scroll.contentView.scroll(to: NSPoint(x: 0, y: body.isFlipped ? 0 : full - visible))
        root.addSubview(heading)
        root.addSubview(scroll)
        root.addSubview(hint)
        p.contentView = root
        panel = p
        p.orderFrontRegardless()
    }
}
