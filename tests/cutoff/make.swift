// check-cutoff's pictures for tests/run, drawn with AppKit (macOS only, as the check is):
//   cut/Decide.png      a button cut short: "DRŽET NA…" under a whole title
//   meant/Until.png     an ellipsis the app's own string ends in ("Do data…"), and one mid-line
//
//   swift tests/cutoff/make.swift OUT
import AppKit

func draw(_ lines: [String], to path: String) {
    let size = NSSize(width: 640, height: 80 * lines.count + 40)
    let image = NSImage(size: size)
    image.lockFocus()
    NSColor.white.setFill()
    NSRect(origin: .zero, size: size).fill()
    let style: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 40, weight: .semibold),
                                                .foregroundColor: NSColor.black]
    for (i, line) in lines.enumerated() {
        (line as NSString).draw(at: NSPoint(x: 30, y: size.height - CGFloat(80 * (i + 1))), withAttributes: style)
    }
    image.unlockFocus()
    let bitmap = NSBitmapImageRep(data: image.tiffRepresentation!)!
    let url = URL(fileURLWithPath: path)
    try! FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    try! bitmap.representation(using: .png, properties: [:])!.write(to: url)
}

let out = CommandLine.arguments[1]
draw(["Rozhodni se", "DRŽET NA…"], to: "\(out)/cut/Decide.png")
draw(["Do data…", "Načítání… hotovo"], to: "\(out)/meant/Until.png")
