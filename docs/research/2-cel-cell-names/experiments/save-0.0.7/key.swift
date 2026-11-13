// Each argument: "k:<virtual keycode>" presses that key; "t:<text>" types the text.
import CoreGraphics
import Foundation

func press(_ code: CGKeyCode) {
    CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: true)?.post(tap: .cghidEventTap)
    usleep(50_000)
    CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: false)?.post(tap: .cghidEventTap)
    usleep(150_000)
}

for arg in CommandLine.arguments.dropFirst() {
    if arg.hasPrefix("k:") {
        press(CGKeyCode(Int(arg.dropFirst(2))!))
    } else if arg.hasPrefix("t:") {
        for ch in arg.dropFirst(2).utf16 {
            var c = ch
            let down = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true)
            down?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &c)
            down?.post(tap: .cghidEventTap)
            usleep(20_000)
            let up = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false)
            up?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &c)
            up?.post(tap: .cghidEventTap)
            usleep(30_000)
        }
    }
    usleep(300_000)
}
