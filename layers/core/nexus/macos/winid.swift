// Prints "id x y w h" for the largest on-screen window owned by "openmw",
// in global points (top-left origin).
import CoreGraphics

let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
var best: (id: Int, b: [String: Double])? = nil
for w in list {
    guard let owner = w[kCGWindowOwnerName as String] as? String,
          owner.lowercased() == "openmw",
          let id = w[kCGWindowNumber as String] as? Int,
          let b = w[kCGWindowBounds as String] as? [String: Double] else { continue }
    let area = (b["Width"] ?? 0) * (b["Height"] ?? 0)
    if best == nil || area > (best!.b["Width"]! * best!.b["Height"]!) { best = (id, b) }
}
guard let best else { exit(1) }
print(best.id, Int(best.b["X"]!), Int(best.b["Y"]!), Int(best.b["Width"]!), Int(best.b["Height"]!))
