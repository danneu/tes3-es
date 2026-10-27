// Clicks the left mouse button at each "x,y" argument (global points),
// pausing between clicks so the game sees each one.
import CoreGraphics
import Foundation

for arg in CommandLine.arguments.dropFirst() {
    let parts = arg.split(separator: ",").compactMap { Double($0) }
    let p = CGPoint(x: parts[0], y: parts[1])
    for type in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] {
        let button: CGMouseButton = .left
        CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: p, mouseButton: button)?
            .post(tap: .cghidEventTap)
        usleep(80_000)
    }
    usleep(600_000)
}
