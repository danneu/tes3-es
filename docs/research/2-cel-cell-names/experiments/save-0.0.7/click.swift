// Moves to each "x,y" (global points) and clicks; "m:x,y" only moves (hover).
import CoreGraphics
import Foundation

for raw in CommandLine.arguments.dropFirst() {
    let hover = raw.hasPrefix("m:")
    let arg = hover ? String(raw.dropFirst(2)) : raw
    let parts = arg.split(separator: ",").compactMap { Double($0) }
    let p = CGPoint(x: parts[0], y: parts[1])
    let types: [CGEventType] = hover ? [.mouseMoved] : [.mouseMoved, .leftMouseDown, .leftMouseUp]
    for type in types {
        CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: p, mouseButton: .left)?
            .post(tap: .cghidEventTap)
        usleep(80_000)
    }
    usleep(600_000)
}
