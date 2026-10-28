// Records one window and its app's sound to a .mov until stdin closes.
// Prints "TES3ES_REC_FIRST" when the first frame is written, so the caller
// can line the file up with its own clock.
//
//     record <window id> <out.mov>
import AppKit
import AVFoundation
import ScreenCaptureKit

// A command-line tool has no window-server connection until something
// asks for one, and ScreenCaptureKit asserts without it.
_ = NSApplication.shared

let args = CommandLine.arguments
guard args.count == 3, let windowID = CGWindowID(args[1]) else {
    FileHandle.standardError.write("usage: record <window id> <out.mov>\n".data(using: .utf8)!)
    exit(2)
}
let out = URL(fileURLWithPath: args[2])
try? FileManager.default.removeItem(at: out)

final class Recorder: NSObject, SCStreamOutput {
    let writer: AVAssetWriter
    let video: AVAssetWriterInput
    let audio: AVAssetWriterInput
    var started = false

    init(url: URL, width: Int, height: Int) throws {
        writer = try AVAssetWriter(outputURL: url, fileType: .mov)
        video = AVAssetWriterInput(mediaType: .video, outputSettings: [
            AVVideoCodecKey: AVVideoCodecType.h264,
            AVVideoWidthKey: width,
            AVVideoHeightKey: height,
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 60_000_000],
        ])
        audio = AVAssetWriterInput(mediaType: .audio, outputSettings: [
            AVFormatIDKey: kAudioFormatMPEG4AAC,
            AVSampleRateKey: 48_000,
            AVNumberOfChannelsKey: 2,
            AVEncoderBitRateKey: 256_000,
        ])
        video.expectsMediaDataInRealTime = true
        audio.expectsMediaDataInRealTime = true
        writer.add(video)
        writer.add(audio)
        writer.startWriting()
    }

    func stream(_ stream: SCStream, didOutputSampleBuffer buffer: CMSampleBuffer,
                of type: SCStreamOutputType) {
        guard buffer.isValid else { return }
        switch type {
        case .screen:
            // Idle frames repeat the last one and carry no image.
            guard let attachments = CMSampleBufferGetSampleAttachmentsArray(
                      buffer, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]],
                  let raw = attachments.first?[.status] as? Int,
                  SCFrameStatus(rawValue: raw) == .complete else { return }
            if !started {
                writer.startSession(atSourceTime: buffer.presentationTimeStamp)
                started = true
                print("TES3ES_REC_FIRST")
                fflush(stdout)
            }
            if video.isReadyForMoreMediaData { video.append(buffer) }
        case .audio:
            if started && audio.isReadyForMoreMediaData { audio.append(buffer) }
        default:
            break
        }
    }
}

// Runs one of SCStream's completion-handler calls to its end. Swift binds
// `try await run(stream.startCapture)` to the handler form with a nil handler,
// which drops its error.
func run(_ call: (@escaping (Error?) -> Void) -> Void) async throws {
    try await withCheckedThrowingContinuation { (done: CheckedContinuation<Void, Error>) in
        call { error in
            if let error { done.resume(throwing: error) } else { done.resume() }
        }
    }
}

let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
guard let window = content.windows.first(where: { $0.windowID == windowID }) else {
    FileHandle.standardError.write("record: no window \(windowID)\n".data(using: .utf8)!)
    exit(1)
}
let filter = SCContentFilter(desktopIndependentWindow: window)
let scale = CGFloat(filter.pointPixelScale)
let width = Int(filter.contentRect.width * scale)
let height = Int(filter.contentRect.height * scale)

let config = SCStreamConfiguration()
config.width = width
config.height = height
config.minimumFrameInterval = CMTime(value: 1, timescale: 60)
config.showsCursor = false
config.capturesAudio = true
config.excludesCurrentProcessAudio = true
config.sampleRate = 48_000
config.channelCount = 2

let recorder = try Recorder(url: out, width: width, height: height)
let queue = DispatchQueue(label: "record")
let stream = SCStream(filter: filter, configuration: config, delegate: nil)
try stream.addStreamOutput(recorder, type: .screen, sampleHandlerQueue: queue)
try stream.addStreamOutput(recorder, type: .audio, sampleHandlerQueue: queue)
try await run(stream.startCapture)

while readLine() != nil {}

try await run(stream.stopCapture)
queue.sync {
    recorder.video.markAsFinished()
    recorder.audio.markAsFinished()
}
await recorder.writer.finishWriting()
if recorder.writer.status != .completed {
    FileHandle.standardError.write("record: \(String(describing: recorder.writer.error))\n".data(using: .utf8)!)
    exit(1)
}
