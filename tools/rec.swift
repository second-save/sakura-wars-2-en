// Records ONE window (never the screen) to a movie without sound: rec WINDOW_ID SECONDS OUT.mp4   (swiftc -O tools/rec.swift -o work/rec)
import AppKit
import AVFoundation
import ScreenCaptureKit

final class Rec: NSObject, SCStreamOutput {
  let input: AVAssetWriterInput, writer: AVAssetWriter; var started = false, n = 0
  init(_ w: AVAssetWriter, _ i: AVAssetWriterInput) { writer = w; input = i }
  func stream(_ s: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of type: SCStreamOutputType) {
    guard type == .screen, CMSampleBufferGetImageBuffer(b) != nil else { return }
    if !started { writer.startSession(atSourceTime: CMSampleBufferGetPresentationTimeStamp(b)); started = true }
    if input.isReadyForMoreMediaData { input.append(b); n += 1 }
  }
}
_ = CGMainDisplayID()          // connects to the window server
let a = CommandLine.arguments, id = UInt32(a[1])!, secs = Double(a[2])!, out = URL(fileURLWithPath: a[3])
Task {
  do {
    let c = try await SCShareableContent.excludingDesktopWindows(true, onScreenWindowsOnly: false)
    guard let win = c.windows.first(where: { $0.windowID == id }) else { print("no window"); exit(1) }
    let f = SCContentFilter(desktopIndependentWindow: win), k = SCStreamConfiguration()
    k.width = Int(win.frame.width) * 2; k.height = Int(win.frame.height) * 2; k.showsCursor = false; k.ignoreShadowsSingleWindow = true
    k.minimumFrameInterval = CMTime(value: 1, timescale: 60); k.pixelFormat = kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange; k.queueDepth = 8
    try? FileManager.default.removeItem(at: out)
    let w = try AVAssetWriter(outputURL: out, fileType: .mp4)
    let i = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: k.width, AVVideoHeightKey: k.height,
      AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 25_000_000]])
    i.expectsMediaDataInRealTime = true; w.add(i); w.startWriting()
    let r = Rec(w, i), s = SCStream(filter: f, configuration: k, delegate: nil)
    try s.addStreamOutput(r, type: .screen, sampleHandlerQueue: DispatchQueue(label: "rec")); try await s.startCapture()
    try await Task.sleep(nanoseconds: UInt64(secs * 1e9)); try await s.stopCapture(); i.markAsFinished(); await w.finishWriting()
    print(out.lastPathComponent, r.n, "frames", k.width, k.height); exit(r.n > 0 ? 0 : 1)
  } catch { print("error", error); exit(1) }
}
RunLoop.main.run()
